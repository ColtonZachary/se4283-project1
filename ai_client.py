"""AI model access component.

All calls to external AI services go through an AIClient. Generators depend
on the abstract interface, so tests can use a fake client and the real
provider can be swapped by changing config.json.

Every external call is retried up to `max_retries` times after the first
attempt fails (SRS 3.4.1). If every attempt fails, an AIServiceError is raised
and the failure is logged.
"""

import base64
import io
import time
from abc import ABC, abstractmethod

from config import get_api_token
from logging_setup import get_logger

logger = get_logger("ai_client")


class AIServiceError(Exception):
    """An external AI service could not complete a request."""


class AIClient(ABC):

    @abstractmethod
    def generate_image(self, prompt):
        """Return PNG bytes for an image generated from the prompt."""

    @abstractmethod
    def generate_text(self, prompt):
        """Return the model's text response to the prompt."""

    @abstractmethod
    def analyze_image(self, image_bytes, instructions):
        """Return the model's text analysis of the image."""


def call_with_retry(func, *, operation, max_retries=3, retry_delay_seconds=2,
                    log=logger, sleep=time.sleep):
    """Call func(); on failure retry up to max_retries more times.

    Raises AIServiceError once all attempts have failed.
    """
    attempts = max_retries + 1
    last_error = None

    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as error:  # any failure from the external service
            last_error = error
            log.warning(
                "%s failed (attempt %d of %d): %s",
                operation, attempt, attempts, error
            )
            if attempt < attempts and retry_delay_seconds > 0:
                sleep(retry_delay_seconds)

    log.error(
        "%s failed after %d attempts: %s", operation, attempts, last_error
    )
    raise AIServiceError(
        f"{operation} failed after {attempts} attempts: {last_error}"
    ) from last_error


def _image_to_png_bytes(image):
    """Convert whatever the provider returns into PNG bytes."""
    if isinstance(image, (bytes, bytearray)):
        return bytes(image)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class HuggingFaceClient(AIClient):
    """AIClient backed by the Hugging Face Inference API."""

    def __init__(self, token, models, *, timeout_seconds=60, max_retries=3,
                 retry_delay_seconds=2, inference_provider="auto",
                 inference_client=None):
        self.models = models
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds

        if inference_client is None:
            # Imported here so the rest of the system (and the tests) can run
            # without huggingface_hub installed.
            from huggingface_hub import InferenceClient
            inference_client = InferenceClient(
                provider=inference_provider,
                api_key=token,
                timeout=timeout_seconds,
            )
        self.client = inference_client

    @classmethod
    def from_config(cls, config, **kwargs):
        ai = config["ai"]
        return cls(
            token=get_api_token(ai.get("token_env_var", "HF_TOKEN")),
            models=ai["models"],
            timeout_seconds=ai.get("timeout_seconds", 60),
            max_retries=ai.get("max_retries", 3),
            retry_delay_seconds=ai.get("retry_delay_seconds", 2),
            inference_provider=ai.get("inference_provider", "auto"),
            **kwargs,
        )

    def _retry(self, func, operation):
        return call_with_retry(
            func,
            operation=operation,
            max_retries=self.max_retries,
            retry_delay_seconds=self.retry_delay_seconds,
        )

    def generate_image(self, prompt):
        model = self.models["image_generation"]
        image = self._retry(
            lambda: self.client.text_to_image(prompt, model=model),
            operation=f"Image generation ({model})",
        )
        return _image_to_png_bytes(image)

    def generate_text(self, prompt):
        model = self.models["text_generation"]
        response = self._retry(
            lambda: self.client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model=model,
                max_tokens=500,
            ),
            operation=f"Text generation ({model})",
        )
        return response.choices[0].message.content.strip()

    def analyze_image(self, image_bytes, instructions):
        model = self.models["image_analysis"]
        encoded = base64.b64encode(image_bytes).decode("ascii")
        messages = [{
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{encoded}"},
                },
                {"type": "text", "text": instructions},
            ],
        }]
        response = self._retry(
            lambda: self.client.chat_completion(
                messages=messages,
                model=model,
                max_tokens=500,
            ),
            operation=f"Image analysis ({model})",
        )
        return response.choices[0].message.content.strip()


class OpenAIClient(AIClient):
    """AIClient backed by the OpenAI API (the key the professor gave us)."""

    def __init__(self, token, models, *, timeout_seconds=180, max_retries=3,
                 retry_delay_seconds=2, image_size="1024x1024",
                 image_quality="medium", openai_client=None):
        self.models = models
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self.image_size = image_size
        self.image_quality = image_quality

        if openai_client is None:
            # imported here so tests dont need the openai package
            from openai import OpenAI
            openai_client = OpenAI(api_key=token, timeout=timeout_seconds,
                                   max_retries=0)  # we do our own retries
        self.client = openai_client

    @classmethod
    def from_config(cls, config, **kwargs):
        ai = config["ai"]
        return cls(
            token=get_api_token(ai.get("token_env_var", "OPENAI_API_KEY")),
            models=ai["models"],
            timeout_seconds=ai.get("timeout_seconds", 180),
            max_retries=ai.get("max_retries", 3),
            retry_delay_seconds=ai.get("retry_delay_seconds", 2),
            image_size=ai.get("image_size", "1024x1024"),
            image_quality=ai.get("image_quality", "medium"),
            **kwargs,
        )

    def _retry(self, func, operation):
        return call_with_retry(
            func,
            operation=operation,
            max_retries=self.max_retries,
            retry_delay_seconds=self.retry_delay_seconds,
        )

    # makes one image and returns it as png bytes
    def generate_image(self, prompt):
        model = self.models["image_generation"]
        result = self._retry(
            lambda: self.client.images.generate(
                model=model,
                prompt=prompt,
                size=self.image_size,
                quality=self.image_quality,
                n=1,  # only 1 image per call, we have 200 total
            ),
            operation=f"Image generation ({model})",
        )
        data = base64.b64decode(result.data[0].b64_json)
        return _normalize_png(data)

    # sends a chat message and returns the text reply
    def _chat(self, model, content, operation):
        response = self._retry(
            lambda: self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": content}],
                max_completion_tokens=500,
            ),
            operation=operation,
        )
        return (response.choices[0].message.content or "").strip()

    def generate_text(self, prompt):
        model = self.models["text_generation"]
        return self._chat(model, prompt, f"Text generation ({model})")

    def analyze_image(self, image_bytes, instructions):
        model = self.models["image_analysis"]
        encoded = base64.b64encode(image_bytes).decode("ascii")
        content = [
            {"type": "image_url",
             "image_url": {"url": f"data:image/png;base64,{encoded}"}},
            {"type": "text", "text": instructions},
        ]
        return self._chat(model, content, f"Image analysis ({model})")


def _normalize_png(data):
    """Make sure the bytes are a PNG (OpenAI can send png, jpeg or webp)."""
    if data.startswith(b"\x89PNG"):
        return data
    from PIL import Image
    image = Image.open(io.BytesIO(data))
    return _image_to_png_bytes(image)


def create_ai_client(config):
    """Build the AI client named in config.json."""
    provider = config["ai"].get("provider", "huggingface")

    if provider == "huggingface":
        return HuggingFaceClient.from_config(config)

    if provider == "openai":
        return OpenAIClient.from_config(config)

    raise ValueError(f"Unsupported AI provider: {provider}")
