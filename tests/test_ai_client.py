
import base64
import io
import logging
from types import SimpleNamespace

import pytest
from PIL import Image

from ai_client import (
    AIServiceError,
    HuggingFaceClient,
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
