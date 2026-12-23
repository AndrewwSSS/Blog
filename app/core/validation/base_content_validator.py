from abc import ABC, abstractmethod


class BaseContentValidator(ABC):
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
