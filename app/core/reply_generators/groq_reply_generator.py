import httpx

from app.core.config import settings
from app.core.reply_generators.base_ai_reply_generator import BaseAIReplyGenerator


class GroqReplyGenerator(BaseAIReplyGenerator):
    prompt = (
        "Generate reply for post with title: '{title}',and content: '{content}'."
        "write only on post language, do not translate and always give only one answer"
    )

    def _get_prompt(self, title: str, content: str) -> str:
        return self.prompt.format(title=title, content=content)

    async def generate_post_reply(self, title: str, content: str) -> str:
        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

        body = {
            "model": settings.GROQ_MODEL,
            "messages": [{"role": "user", "content": self._get_prompt(title, content)}],
            "temperature": 0,
            "reasoning_effort": "low",
        }

        async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions", headers=headers, json=body
            )

        if response.status_code == 200:
            response_data = response.json()
            return response_data["choices"][0]["message"]["content"].strip()
        else:
            raise Exception(
                f"Groq API returned an error: {response.status_code=}, {response.text=}"
            )
