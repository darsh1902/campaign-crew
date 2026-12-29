"""These tests use a fake OpenAI client, so they are free and need no key."""

import base64
import time
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
import openai
import pytest
from pydantic import BaseModel

import llm

FAKE_REQUEST = httpx2.Request("POST", "https://example.com")


class Answer(BaseModel):
    text: str


@pytest.fixture
def fake_parse(monkeypatch):
    """Replace the real OpenAI call with a fake one that each test controls."""
    parse = Mock()
    client = Mock(responses=SimpleNamespace(parse=parse))
    client.with_options.return_value = client
    parse.with_options = client.with_options
    monkeypatch.setattr(llm, "get_client", lambda: client)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    return parse


def ask() -> Answer:
    return llm.generate_structured("instructions", "input", Answer)


def test_returns_the_structured_answer(fake_parse):
    fake_parse.return_value = SimpleNamespace(output_parsed=Answer(text="hi"))

    assert ask() == Answer(text="hi")
    assert fake_parse.call_args.kwargs["model"] == "test-model"
    assert fake_parse.call_args.kwargs["text_format"] is Answer


def test_empty_answer_becomes_an_error(fake_parse):
    fake_parse.return_value = SimpleNamespace(output_parsed=None, status="incomplete")

    with pytest.raises(llm.LLMError, match="usable answer"):
        ask()


@pytest.mark.parametrize(
    ("error_class", "status", "code", "expected"),
    [
        (openai.AuthenticationError, 401, "invalid_api_key", "rejected the API key"),
        (openai.RateLimitError, 429, "insufficient_quota", "no credit left"),
        (openai.RateLimitError, 429, "rate_limit_exceeded", "too many requests"),
        (openai.NotFoundError, 404, "model_not_found", "chosen model"),
        (openai.InternalServerError, 500, None, "request failed"),
    ],
)
def test_openai_errors_become_safe_messages(
    fake_parse, caplog, error_class, status, code, expected
):
    fake_parse.side_effect = error_class(
        "private detail sk-secret",
        response=httpx2.Response(status, request=FAKE_REQUEST),
        body={"code": code},
    )

    with pytest.raises(llm.LLMError, match=expected) as caught:
        ask()

    assert "sk-secret" not in str(caught.value)
    assert "sk-secret" not in caplog.text


def test_timeout_has_its_own_message(fake_parse):
    fake_parse.side_effect = openai.APITimeoutError(request=FAKE_REQUEST)

    with pytest.raises(llm.LLMError, match="too long"):
        ask()


@pytest.mark.parametrize("key", ["", "your_openai_api_key"])
def test_missing_key_is_explained(monkeypatch, key):
    monkeypatch.setenv("OPENAI_API_KEY", key)
    llm.get_client.cache_clear()

    with pytest.raises(llm.LLMError, match="key is missing"):
        llm.get_client()


def test_search_web_returns_the_pages_openai_reports(fake_parse):
    def call(**action):
        return SimpleNamespace(type="web_search_call", action=SimpleNamespace(**action))

    fake_parse.return_value = SimpleNamespace(
        output_parsed=Answer(text="hi"),
        output=[
            call(sources=[SimpleNamespace(url="https://a.com")]),
            call(sources=None),
            call(url="https://b.com"),
            SimpleNamespace(type="message"),
        ],
    )

    answer, visited = llm.search_web("instructions", "input", Answer, max_searches=3)

    assert answer == Answer(text="hi")
    assert visited == {"https://a.com", "https://b.com"}
    assert fake_parse.call_args.kwargs["max_tool_calls"] == 3
    assert fake_parse.call_args.kwargs["tool_choice"] == "required"


# --- Images ---


@pytest.fixture
def fake_client(monkeypatch):
    client = Mock()
    client.with_options.return_value = client
    monkeypatch.setattr(llm, "get_client", lambda: client)
    monkeypatch.setenv("OPENAI_IMAGE_MODEL", "test-image-model")
    return client


def draw() -> bytes:
    return llm.generate_image("A desk", size="1024x1280", quality="medium")


def test_generate_image_returns_the_decoded_file(fake_client):
    encoded = base64.b64encode(b"jpeg data").decode()
    fake_client.images.generate.return_value = SimpleNamespace(
        data=[SimpleNamespace(b64_json=encoded)]
    )

    assert draw() == b"jpeg data"
    assert fake_client.images.generate.call_args.kwargs["model"] == "test-image-model"
    # A retry could charge the user twice.
    assert fake_client.with_options.call_args.kwargs["max_retries"] == 0


@pytest.mark.parametrize("data", [None, [], [SimpleNamespace(b64_json=None)]])
def test_missing_image_becomes_an_error(fake_client, data):
    fake_client.images.generate.return_value = SimpleNamespace(data=data)

    with pytest.raises(llm.LLMError, match="did not return an image"):
        draw()


@pytest.mark.parametrize(
    ("error_class", "status", "code", "expected"),
    [
        (openai.PermissionDeniedError, 403, None, "OPENAI_IMAGE_MODEL.*verified"),
        (openai.BadRequestError, 400, "moderation_blocked", "safety check"),
    ],
)
def test_image_errors_become_safe_messages(
    fake_client, caplog, error_class, status, code, expected
):
    fake_client.images.generate.side_effect = error_class(
        "private detail sk-secret",
        response=httpx2.Response(status, request=FAKE_REQUEST),
        body={"code": code},
    )

    with pytest.raises(llm.LLMError, match=expected) as caught:
        draw()

    assert "sk-secret" not in str(caught.value)
    assert "sk-secret" not in caplog.text


def test_missing_image_model_is_explained(fake_client, monkeypatch):
    monkeypatch.setenv("OPENAI_IMAGE_MODEL", "")

    with pytest.raises(llm.LLMError, match="Set OPENAI_IMAGE_MODEL"):
        draw()


# --- The campaign deadline ---


@pytest.fixture
def set_time_left():
    tokens = []
    yield lambda seconds: tokens.append(llm.deadline.set(time.monotonic() + seconds))
    for token in tokens:
        llm.deadline.reset(token)


@pytest.mark.parametrize(
    ("time_left", "timeout", "retries"), [(250, 90, 1), (100, 90, 0), (40, 40, 0)]
)
def test_requests_fit_in_the_time_left(
    fake_parse, set_time_left, time_left, timeout, retries
):
    fake_parse.return_value = SimpleNamespace(output_parsed=Answer(text="hi"))
    set_time_left(time_left)

    ask()

    options = fake_parse.with_options.call_args.kwargs
    assert options["timeout"] == pytest.approx(timeout, abs=1)
    assert options["max_retries"] == retries


def test_nothing_is_sent_when_time_is_up(fake_parse, set_time_left):
    set_time_left(1)

    with pytest.raises(llm.LLMError, match="not enough time"):
        ask()
    fake_parse.assert_not_called()
