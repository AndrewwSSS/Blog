import json
from types import SimpleNamespace

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.reply_generators import get_reply_generator
from app.core.reply_generators.groq_reply_generator import GroqReplyGenerator
from app.core.validation import get_content_validator
from app.core.validation.groq_validator import GroqValidator
from app.core.validation.openai_validator import OpenContentValidator


def test_default_providers_are_groq():
    assert isinstance(get_content_validator(), GroqValidator)
    assert isinstance(get_reply_generator(), GroqReplyGenerator)


def test_content_validator_can_be_switched_to_openai(monkeypatch):
    monkeypatch.setattr(settings, "CONTENT_VALIDATOR", "openai")

    assert isinstance(get_content_validator(), OpenContentValidator)


def test_content_validator_is_read_from_env(required_env, monkeypatch):
    monkeypatch.setenv("CONTENT_VALIDATOR", "openai")

    assert Settings(_env_file=None).CONTENT_VALIDATOR == "openai"


def test_unknown_provider_is_rejected_at_startup(required_env, monkeypatch):
    monkeypatch.setenv("CONTENT_VALIDATOR", "chatbot-9000")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.fixture
def provider_api(monkeypatch):
    """Replace the provider API: records request bodies and returns `api.answer`."""
    api = SimpleNamespace(answer="no", status_code=200, requests=[])

    def handle(request: httpx.Request) -> httpx.Response:
        api.requests.append(json.loads(request.content))
        message = {"role": "assistant", "content": api.answer, "reasoning": "yes or no?"}
        return httpx.Response(api.status_code, json={"choices": [{"message": message}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
    )
    return api


@pytest.mark.parametrize("validator", [GroqValidator, OpenContentValidator])
@pytest.mark.parametrize(
    ("answer", "is_valid"),
    [
        ("no", True),
        ("No.", True),
        (" 'no'\n", True),
        ("yes", False),
        ("Yes.", False),
        ("no idea", False),
        ("", False),
    ],
)
async def test_only_a_plain_no_passes_moderation(provider_api, validator, answer, is_valid):
    provider_api.answer = answer

    assert await validator().validate_comment("text") is is_valid


@pytest.mark.parametrize("validator", [GroqValidator, OpenContentValidator])
async def test_provider_error_is_raised(provider_api, validator):
    provider_api.status_code = 404

    with pytest.raises(Exception, match="API returned an error"):
        await validator().validate_post("text", "title")


async def test_groq_model_setting_is_used_for_moderation_and_replies(provider_api, monkeypatch):
    monkeypatch.setattr(settings, "GROQ_MODEL", "new-groq-model")
    provider_api.answer = " A reply \n"

    await GroqValidator().validate_post("text", "title")
    reply = await GroqReplyGenerator().generate_post_reply("title", "text")

    assert reply == "A reply"
    assert [body["model"] for body in provider_api.requests] == ["new-groq-model"] * 2


async def test_openai_request_uses_model_setting_without_temperature(provider_api, monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_MODEL", "new-openai-model")

    await OpenContentValidator().validate_post("text", "title")

    [body] = provider_api.requests
    assert body["model"] == "new-openai-model"
    assert "temperature" not in body


def test_empty_model_settings_use_the_defaults(required_env, monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "")
    monkeypatch.setenv("OPENAI_MODEL", "")

    loaded = Settings(_env_file=None)

    assert loaded.GROQ_MODEL == "openai/gpt-oss-20b"
    assert loaded.OPENAI_MODEL == "gpt-5.6-terra"
