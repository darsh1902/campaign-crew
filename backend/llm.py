"""The only file that talks to OpenAI. Agents call the functions in here."""

import base64
import logging
import os
import time
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from typing import Any, TypeVar

import openai
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

load_dotenv(Path(__file__).parent / ".env")

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 90
SEARCH_TIMEOUT_SECONDS = 180  # Searching the web takes longer.
IMAGE_TIMEOUT_SECONDS = 180  # Images can take up to two minutes.
MIN_SECONDS_FOR_A_REQUEST = 5
PLACEHOLDER_KEY = "your_openai_api_key"

# When the current campaign must be finished, on the time.monotonic() clock.
# None means there is no deadline.
deadline: ContextVar[float | None] = ContextVar("deadline", default=None)

# "OutputModel" stands for whichever Pydantic model the caller asks for.
OutputModel = TypeVar("OutputModel", bound=BaseModel)


class LLMError(Exception):
    """An AI request failed. The message is safe to show to the user."""


@lru_cache
def get_client() -> openai.OpenAI:
    """Create the OpenAI client once, the first time it is needed."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == PLACEHOLDER_KEY:
        raise LLMError("The OpenAI API key is missing. Add it to backend/.env.")
    return openai.OpenAI(api_key=api_key, timeout=TIMEOUT_SECONDS)


def get_model(setting: str = "OPENAI_MODEL") -> str:
    """Read a model name from backend/.env. Images use OPENAI_IMAGE_MODEL."""
    model = os.getenv(setting, "").strip()
    if not model:
        raise LLMError(f"The OpenAI model is missing. Set {setting} in backend/.env.")
    return model


def generate_structured(
    instructions: str, user_input: str, output_model: type[OutputModel]
) -> OutputModel:
    """Ask the AI a question and get the answer back as `output_model`."""
    answer, _ = _request(instructions, user_input, output_model)
    return answer


def search_web(
    instructions: str,
    user_input: str,
    output_model: type[OutputModel],
    max_searches: int,
) -> tuple[OutputModel, set[str]]:
    """Like generate_structured(), but the AI must search the web first.

    Also returns the addresses of the pages the search really visited, reported
    by OpenAI and not written by the AI, so callers can check its links.
    """
    answer, response = _request(
        instructions,
        user_input,
        output_model,
        tools=[{"type": "web_search"}],
        tool_choice="required",
        max_tool_calls=max_searches,
        include=["web_search_call.action.sources"],
        timeout=SEARCH_TIMEOUT_SECONDS,
    )

    visited = set()
    for item in response.output:
        if item.type != "web_search_call":
            continue
        for source in getattr(item.action, "sources", None) or []:
            visited.add(source.url)
        if getattr(item.action, "url", None):
            visited.add(item.action.url)
    return answer, visited


def generate_image(prompt: str, size: str, quality: str) -> bytes:
    """Create one image and return it as the contents of a JPEG file."""
    # The OpenAI library normally retries failed requests by itself. That is
    # switched off here, so one click can never pay for several images.
    client = get_client().with_options(timeout=IMAGE_TIMEOUT_SECONDS, max_retries=0)
    model = get_model("OPENAI_IMAGE_MODEL")

    try:
        response = client.images.generate(
            model=model,
            prompt=prompt,
            size=size,
            quality=quality,
            output_format="jpeg",
        )
    except openai.OpenAIError as error:
        raise _to_llm_error(error, "OPENAI_IMAGE_MODEL") from error

    if not response.data or not response.data[0].b64_json:
        logger.error("OpenAI returned no image")
        raise LLMError("The AI did not return an image. Please try again.")
    return base64.b64decode(response.data[0].b64_json)


def _request(
    instructions: str,
    user_input: str,
    output_model: type[OutputModel],
    **options: Any,
) -> tuple[OutputModel, Any]:
    """Send one request. Returns the answer and OpenAI's full response."""
    timeout, retries = _time_allowed(options.pop("timeout", TIMEOUT_SECONDS))
    client = get_client().with_options(timeout=timeout, max_retries=retries)
    model = get_model()

    try:
        response = client.responses.parse(
            model=model,
            instructions=instructions,
            input=user_input,
            text_format=output_model,
            **options,
        )
    except (openai.OpenAIError, ValidationError) as error:
        raise _to_llm_error(error, "OPENAI_MODEL") from error

    # Empty when the AI refuses to answer or stops too early.
    if response.output_parsed is None:
        logger.error("OpenAI returned no usable answer (status=%s)", response.status)
        raise LLMError("The AI did not return a usable answer. Please try again.")

    return response.output_parsed, response


def _time_allowed(timeout: float) -> tuple[float, int]:
    """How long a request may take and how often to retry it before the deadline."""
    finish_by = deadline.get()
    if finish_by is None:
        return timeout, 1
    time_left = finish_by - time.monotonic()
    if time_left < MIN_SECONDS_FOR_A_REQUEST:
        raise LLMError("There was not enough time left to finish this step.")
    return min(timeout, time_left), 1 if time_left > timeout * 2 else 0


def _to_llm_error(error: Exception, model_setting: str) -> LLMError:
    """Log the problem, and return an error that is safe to show to the user."""
    # Log only the type and codes: full messages can contain private details.
    logger.error(
        "OpenAI request failed: %s (status=%s, code=%s)",
        type(error).__name__,
        getattr(error, "status_code", None),
        getattr(error, "code", None),
    )
    return LLMError(_friendly_message(error, model_setting))


def _friendly_message(error: Exception, model_setting: str) -> str:
    if isinstance(error, openai.AuthenticationError):
        return "OpenAI rejected the API key. Check it in backend/.env."
    if isinstance(error, openai.RateLimitError):
        if error.code == "insufficient_quota":
            return "The OpenAI account has no credit left. Check its billing page."
        return "OpenAI is receiving too many requests. Wait a moment and try again."
    if isinstance(error, (openai.NotFoundError, openai.PermissionDeniedError)):
        message = f"This OpenAI account cannot use the chosen model. Check {model_setting}."
        if model_setting == "OPENAI_IMAGE_MODEL":
            message += " Image models may also need a verified OpenAI organization."
        return message
    if getattr(error, "code", None) == "moderation_blocked":
        return "OpenAI's safety check blocked this image. Try a different request."
    if isinstance(error, openai.APITimeoutError):
        return "The AI took too long to answer. Please try again."
    if isinstance(error, openai.APIConnectionError):
        return "Could not reach OpenAI. Check your internet connection."
    if isinstance(error, ValidationError):
        return "The AI answered in an unexpected format. Please try again."
    return "The AI request failed. Please try again."
