from abc import ABC, abstractmethod
from http import HTTPStatus

import httpx

from app.core.config import settings


class ContentCheckError(Exception):
    """The AI provider did not check the text."""


class TemporaryContentCheckError(ContentCheckError):
    """The check failed for a reason that can pass, such as a timeout or a rate limit."""


class BaseContentValidator(ABC):
    @staticmethod
    async def _ask(url: str, api_key: str | None, body: dict) -> str:
        """Send a chat completion request and return the answer.

        Raises TemporaryContentCheckError when a retry can help, else ContentCheckError.
        """
        try:
            async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
                response = await client.post(
                    url, headers={"Authorization": f"Bearer {api_key}"}, json=body
                )
        except httpx.RequestError as e:
            raise TemporaryContentCheckError(f"AI provider request failed: {e!r}") from e

        if response.status_code != HTTPStatus.OK:
            message = f"AI provider API returned an error: {response.status_code}, {response.text}"
            if response.status_code == HTTPStatus.TOO_MANY_REQUESTS or response.is_server_error:
                raise TemporaryContentCheckError(message)
            raise ContentCheckError(message)

        try:
            answer = response.json()["choices"][0]["message"]["content"]
        except (ValueError, LookupError, TypeError) as e:
            raise TemporaryContentCheckError("AI provider sent an unexpected response") from e
        if not isinstance(answer, str):
            raise TemporaryContentCheckError("AI provider sent no answer")
        return answer

    @staticmethod
    def _is_no(answer: str) -> bool:
        """Return True only for a plain "no", ignoring case, quotes and a final full stop."""
        return answer.strip(" \t\r\n.'\"").lower() == "no"

    @abstractmethod
    async def validate_post(self, content: str, title: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def validate_comment(self, content: str) -> bool:
        raise NotImplementedError
