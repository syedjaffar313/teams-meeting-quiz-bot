import json
import logging
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AsyncAzureOpenAI
from config import Config

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a meeting quiz generator. Given a meeting transcript and/or presentation \
deck content, produce exactly 5 multiple-choice questions that test comprehension \
of the key topics discussed.

Rules:
- Each question has 4 answer options (A-D) with exactly one correct answer.
- Questions should cover the most important concepts, decisions, and takeaways.
- If both a transcript and deck are provided, blend content from both.
- Return ONLY valid JSON — an array of objects with keys:
  "question", "options" (array of 4 strings), "answer" (the correct option letter).

Example output:
[
  {
    "question": "What was the main goal discussed?",
    "options": ["Increase revenue", "Reduce costs", "Hire more staff", "Launch new product"],
    "answer": "A"
  }
]
"""


class QuestionGenerator:
    def __init__(self):
        credential = DefaultAzureCredential()
        token_provider = get_bearer_token_provider(
            credential, "https://cognitiveservices.azure.com/.default"
        )
        self._client = AsyncAzureOpenAI(
            azure_endpoint=Config.AZURE_OPENAI_ENDPOINT,
            azure_ad_token_provider=token_provider,
            api_version=Config.AZURE_OPENAI_API_VERSION,
        )

    async def generate(
        self,
        transcript: str | None = None,
        deck_text: str | None = None,
    ) -> list[dict]:
        """Generate quiz questions from transcript and/or deck content."""
        user_parts: list[str] = []
        if transcript:
            user_parts.append(f"## Meeting Transcript\n{transcript}")
        if deck_text:
            user_parts.append(f"## Presentation Deck\n{deck_text}")

        if not user_parts:
            return []

        user_message = "\n\n".join(user_parts)

        # Truncate to stay within context limits (~120k chars ≈ ~30k tokens)
        max_chars = 120_000
        if len(user_message) > max_chars:
            user_message = user_message[:max_chars] + "\n\n[Content truncated]"

        try:
            response = await self._client.chat.completions.create(
                model=Config.AZURE_OPENAI_DEPLOYMENT,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.7,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content or "[]"
            parsed = json.loads(content)

            # Handle both {"questions": [...]} and [...] formats
            if isinstance(parsed, dict):
                questions = parsed.get("questions", [])
            elif isinstance(parsed, list):
                questions = parsed
            else:
                questions = []

            # Validate structure
            validated: list[dict] = []
            for q in questions:
                if (
                    isinstance(q, dict)
                    and "question" in q
                    and "options" in q
                    and "answer" in q
                    and isinstance(q["options"], list)
                    and len(q["options"]) == 4
                ):
                    validated.append(q)

            return validated[:5]

        except Exception:
            logger.exception("Azure OpenAI call failed")
            return []
