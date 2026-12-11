
import base64
import io
import logging
from types import SimpleNamespace

import pytest
from PIL import Image

from ai_client import (
    AIServiceError,
    HuggingFaceClient,
    OpenAIClient,
    call_with_retry,
    create_ai_client,
)

MODELS = {
    "image_generation": "img-model",
    "text_generation": "text-model",
    "image_analysis": "vision-model",
}


def chat_response(text):
    message = SimpleNamespace(content=text)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeInferenceClient:
    """Stands in for huggingface_hub.InferenceClient; fails `failures` times."""

    def __init__(self, failures=0):
        self.failures = failures
        self.calls = []

    def _maybe_fail(self):
        if self.failures > 0:
            self.failures -= 1
            raise TimeoutError("service timed out")

    def text_to_image(self, prompt, model):
        self.calls.append(("text_to_image", prompt, model))
        self._maybe_fail()
        return Image.new("RGB", (8, 8), "red")

    def chat_completion(self, messages, model, max_tokens):
        self.calls.append(("chat_completion", messages, model))
        self._maybe_fail()
        return chat_response("  model reply  ")


def make_client(failures=0):
    fake = FakeInferenceClient(failures)
    client = HuggingFaceClient(
        token="unused",
        models=MODELS,
        max_retries=3,
        retry_delay_seconds=0,
        inference_client=fake,
    )
    return client, fake


# --- call_with_retry -------------------------------------------------------

def test_retry_returns_on_first_success():
    calls = []

    result = call_with_retry(
        lambda: calls.append(1) or "ok",
        operation="test", retry_delay_seconds=0,
    )

    assert result == "ok"
    assert len(calls) == 1


def test_retry_recovers_after_failures():
    attempts = {"count": 0}

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ConnectionError("down")
        return "ok"

    assert call_with_retry(flaky, operation="test",
                           retry_delay_seconds=0) == "ok"
    assert attempts["count"] == 3


def test_retry_gives_up_after_three_retries():
    attempts = {"count": 0}

    def always_fails():
        attempts["count"] += 1
        raise ConnectionError("down")

    with pytest.raises(AIServiceError, match="4 attempts"):
        call_with_retry(always_fails, operation="test",
                        max_retries=3, retry_delay_seconds=0)

    # One initial attempt plus three retries.
    assert attempts["count"] == 4


def test_retry_waits_between_attempts():
    sleeps = []

    with pytest.raises(AIServiceError):
        call_with_retry(lambda: 1 / 0, operation="test", max_retries=2,
                        retry_delay_seconds=5, sleep=sleeps.append)

    # No sleep after the final attempt.
    assert sleeps == [5, 5]


def test_final_failure_is_logged(caplog):
    with caplog.at_level(logging.ERROR, logger="imagegen"):
        with pytest.raises(AIServiceError):
            call_with_retry(lambda: 1 / 0, operation="Image generation",
                            max_retries=0, retry_delay_seconds=0)

    records = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(records) == 1
    assert records[0].name == "imagegen.ai_client"
    assert "Image generation" in records[0].getMessage()


# --- HuggingFaceClient -----------------------------------------------------

def test_generate_image_returns_png_bytes():
    client, fake = make_client()

    data = client.generate_image("a tornado")

    assert data.startswith(b"\x89PNG")
    assert Image.open(io.BytesIO(data)).size == (8, 8)
    assert fake.calls[0] == ("text_to_image", "a tornado", "img-model")


def test_generate_image_retries_then_succeeds():
    client, fake = make_client(failures=2)

    data = client.generate_image("a tornado")

    assert data.startswith(b"\x89PNG")
    assert len(fake.calls) == 3


def test_generate_image_raises_after_all_retries():
    client, fake = make_client(failures=10)

    with pytest.raises(AIServiceError):
        client.generate_image("a tornado")

    assert len(fake.calls) == 4


def test_generate_text():
    client, fake = make_client()

    assert client.generate_text("write a prompt") == "model reply"

    _, messages, model = fake.calls[0]
    assert model == "text-model"
    assert messages == [{"role": "user", "content": "write a prompt"}]


def test_analyze_image_sends_image_and_instructions():
    client, fake = make_client()
    image_bytes = b"\x89PNG fake image"

    assert client.analyze_image(image_bytes, "find mismatches") == "model reply"

    _, messages, model = fake.calls[0]
    assert model == "vision-model"
    content = messages[0]["content"]
    url = content[0]["image_url"]["url"]
    assert url.startswith("data:image/png;base64,")
    assert base64.b64decode(url.split(",", 1)[1]) == image_bytes
    assert content[1] == {"type": "text", "text": "find mismatches"}


def test_create_ai_client_rejects_unknown_provider():
    with pytest.raises(ValueError):
        create_ai_client({"ai": {"provider": "nope", "models": MODELS}})


# OpenAIClient tests (fake client, no network, no images used up)

class FakeOpenAI:
    """Stands in for openai.OpenAI; fails `failures` times."""

    def __init__(self, failures=0, image_bytes=None):
        self.failures = failures
        self.calls = []
        if image_bytes is None:
            buffer = io.BytesIO()
            Image.new("RGB", (8, 8), "blue").save(buffer, format="PNG")
            image_bytes = buffer.getvalue()
        self.image_bytes = image_bytes
        self.images = SimpleNamespace(generate=self._generate)
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create))

    def _maybe_fail(self):
        if self.failures > 0:
            self.failures -= 1
            raise TimeoutError("service timed out")

    def _generate(self, **kwargs):
        self.calls.append(("images.generate", kwargs))
        self._maybe_fail()
        encoded = base64.b64encode(self.image_bytes).decode("ascii")
        return SimpleNamespace(data=[SimpleNamespace(b64_json=encoded)])

    def _create(self, **kwargs):
        self.calls.append(("chat.completions.create", kwargs))
        self._maybe_fail()
        return chat_response("  model reply  ")


def make_openai_client(failures=0, image_bytes=None):
    fake = FakeOpenAI(failures, image_bytes)
    client = OpenAIClient(token="unused", models=MODELS, max_retries=3,
                          retry_delay_seconds=0, openai_client=fake)
    return client, fake


def test_openai_generate_image_returns_png_bytes():
    client, fake = make_openai_client()

    data = client.generate_image("a tornado")

    assert data.startswith(b"\x89PNG")
    _, kwargs = fake.calls[0]
    assert kwargs["model"] == "img-model"
    assert kwargs["prompt"] == "a tornado"
    assert kwargs["n"] == 1


def test_openai_converts_jpeg_to_png():
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "green").save(buffer, format="JPEG")
    client, _ = make_openai_client(image_bytes=buffer.getvalue())

    data = client.generate_image("a flood")

    assert data.startswith(b"\x89PNG")


def test_openai_retries_then_raises():
    client, fake = make_openai_client(failures=10)

    with pytest.raises(AIServiceError):
        client.generate_image("a tornado")

    assert len(fake.calls) == 4


def test_openai_generate_text():
    client, fake = make_openai_client()

    assert client.generate_text("write a prompt") == "model reply"
    _, kwargs = fake.calls[0]
    assert kwargs["model"] == "text-model"
    assert kwargs["messages"] == [{"role": "user", "content": "write a prompt"}]


def test_openai_analyze_image_sends_image_and_instructions():
    client, fake = make_openai_client()

    assert client.analyze_image(b"\x89PNG fake", "find mismatches") == "model reply"
    _, kwargs = fake.calls[0]
    assert kwargs["model"] == "vision-model"
    content = kwargs["messages"][0]["content"]
    assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert content[1] == {"type": "text", "text": "find mismatches"}


def test_create_ai_client_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    config = {"ai": {"provider": "openai", "token_env_var": "OPENAI_API_KEY",
                     "models": MODELS}}

    assert isinstance(create_ai_client(config), OpenAIClient)
