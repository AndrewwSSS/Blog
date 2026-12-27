from app.core.config import settings
from app.core.validation.base_content_validator import BaseContentValidator


class OpenContentValidator(BaseContentValidator):
    VALIDATE_POST_PROMT_TEMPLATE = """
        Title: "{title}"
        Content: "{content}"
        Task: Based on the content of the post, determine if it contains
        any offensive language or profanity.
        Respond only with a clear 'yes' or 'no'.
    """

    def _get_content_by_template(self, content: str, title: str) -> str:
        return self.VALIDATE_POST_PROMT_TEMPLATE.format(title=title, content=content)

    async def validate_post(self, content: str, title: str) -> bool:
        body = {
            "model": settings.OPENAI_MODEL,
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": self._get_content_by_template(content, title)},
            ],
            # No temperature: GPT-5 reasoning models can reject any value except the default.
            "reasoning_effort": "low",
        }

        answer = await self._ask(
            "https://api.openai.com/v1/chat/completions", settings.OPENAI_API_KEY, body
        )
        return self._is_no(answer)

    async def validate_comment(self, content: str) -> bool:
        return await self.validate_post(content, "no title provided")
