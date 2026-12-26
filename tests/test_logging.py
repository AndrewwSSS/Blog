import logging

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import Settings
from app.db.session import engine
from app.main import app
from app.repositories.user_repository import UserRepository
from tests.fixtures import engine_test

PASSWORD = "correct-horse-battery"
EMAIL = "private.address@example.com"


@pytest.fixture
def debug_logs(caplog, monkeypatch):
    """Capture logs as with LOG_LEVEL=DEBUG; loggers with their own level keep it."""
    monkeypatch.setattr(logging.root.manager, "disable", logging.NOTSET)
    with caplog.at_level(logging.DEBUG):
        yield caplog


async def test_registration_logs_no_personal_data(debug_logs, session):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/users/register",
            json={"username": "logged_user", "email": EMAIL, "password": PASSWORD},
        )

    assert response.status_code == 201
    user = await UserRepository(session).get_by_email(EMAIL)
    assert debug_logs.records, "nothing was captured, so the checks below prove nothing"
    assert EMAIL not in debug_logs.text
    assert PASSWORD not in debug_logs.text
    assert user.hashed_password not in debug_logs.text


async def test_database_errors_hide_parameters(session):
    with pytest.raises(DBAPIError) as error:
        await session.execute(
            text("SELECT * FROM missing_table WHERE email = :email"), {"email": EMAIL}
        )

    assert EMAIL not in str(error.value)


def test_tests_and_production_engines_both_hide_parameters():
    assert engine.sync_engine.hide_parameters
    assert engine_test.sync_engine.hide_parameters


def test_log_level_defaults_to_info(required_env, monkeypatch):
    monkeypatch.delenv("LOG_LEVEL", raising=False)

    assert Settings(_env_file=None).LOG_LEVEL == "INFO"


@pytest.mark.parametrize("level", ["verbose", "10"])
def test_invalid_log_level_is_rejected(required_env, monkeypatch, level):
    monkeypatch.setenv("LOG_LEVEL", level)

    with pytest.raises(ValidationError, match="LOG_LEVEL"):
        Settings(_env_file=None)
