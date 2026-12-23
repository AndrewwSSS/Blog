import httpx

from app.core.config import settings
from app.core.validation.base_content_validator import BaseContentValidator


class GroqValidator(BaseContentValidator):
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
        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

        body = {
            "model": settings.GROQ_MODEL,
            "messages": [
                {"role": "user", "content": self._get_content_by_template(content, title)}
            ],
            "temperature": 0,
            "reasoning_effort": "low",
        }

        async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions", headers=headers, json=body
            )

        if response.status_code == 200:
            response_data = response.json()
            return self._is_no(response_data["choices"][0]["message"]["content"])
        else:
            raise Exception(
                f"Groq API returned an error: {response.status_code=}, {response.text=}"
            )

    async def validate_comment(self, content: str) -> bool:
        return await self.validate_post(content, "no title provided")
