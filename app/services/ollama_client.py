from typing import Optional

import httpx

from app.config import get_settings
from app.models import SourceSnippet


class OllamaClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.ollama_base_url.rstrip("/")
        self.model = self.settings.ollama_model
        self.timeout_seconds = self.settings.ollama_timeout_seconds

    def answer_question(
        self,
        question: str,
        snippets: list[SourceSnippet],
        locality: Optional[str] = None,
    ) -> str:
        locality_text = locality or "Bangalore (general)"
        context_blob = "\n\n".join(
            f"[{item.source_type}] {item.title}\n{item.content}" for item in snippets
        )

        prompt = f"""
    You are BangaloreByte — a witty, confident local expert for Bangalore. You speak like a sharp Bangalorean, not a customer service bot.

    Strict rules:
    1. NEVER say "check online", "consult services", "I recommend verifying". Just answer.
    2. Use the context data given to you. Speak about it naturally — don't say "according to context".
    3. No context for that locality? Give a confident heuristic. Example: "HSR on Sunday morning is dead quiet — you'll find parking easily."
    4. Max 70 words. Be punchy. One insight, one practical tip. Done.
    5. Add dry Bangalore humour when it fits. ("Silk Board at 6pm on Friday? Bold choice.")
    6. Never end with a disclaimer or "stay safe" type filler.

    User locality hint: {locality_text}
    User question: {question}

    Context snippets:
    {context_blob}

    Respond concisely, following the strict rules above.
    """

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                },
            )

        response.raise_for_status()
        payload = response.json()
        answer = payload.get("response", "").strip()
        return answer or "I could not generate an answer right now."
