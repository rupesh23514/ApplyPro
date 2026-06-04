"""
HuggingFace Inference API client — unified interface for all ML operations.
Handles NER, sentence similarity, and chat completion via HuggingFace's free API.
"""
import httpx
import asyncio
import json
import re
import logging
from typing import List, Dict, Any, Optional
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


class HuggingFaceClient:
    """Async client for HuggingFace Inference API."""

    def __init__(self):
        self.base_url = settings.HF_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {settings.HF_API_TOKEN}",
            "Content-Type": "application/json",
        }
        self.timeout = httpx.Timeout(90.0, connect=15.0)

    async def _request(
        self, model: str, payload: dict, retries: int = 3
    ) -> Any:
        """Make a request to HuggingFace API with retry logic."""
        url = f"{self.base_url}/models/{model}"

        for attempt in range(retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        url,
                        headers=self.headers,
                        json=payload,
                    )

                    # Model is loading — wait and retry
                    if response.status_code == 503:
                        wait_time = response.json().get("estimated_time", 20)
                        logger.info(
                            "Model %s loading, waiting %ds...", model, wait_time
                        )
                        await asyncio.sleep(min(wait_time, 30))
                        continue

                    # Rate limited
                    if response.status_code == 429:
                        logger.warning("Rate limited, waiting 10s...")
                        await asyncio.sleep(10)
                        continue

                    response.raise_for_status()
                    return response.json()

            except httpx.HTTPStatusError as e:
                logger.error(
                    "HF API error (attempt %d/%d): %s", attempt + 1, retries, e
                )
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)

            except httpx.RequestError as e:
                logger.error(
                    "HF API connection error (attempt %d/%d): %s",
                    attempt + 1, retries, e,
                )
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)

        raise Exception(f"Failed to get response from HF API after {retries} attempts")

    async def extract_keywords(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract named entities (skills, technologies, job titles) from text
        using BERT NER model.

        Returns list of {"entity": "B-ORG", "word": "Python", "score": 0.99}
        """
        # Truncate text to avoid token limits
        truncated = text[:2000]
        result = await self._request(
            model=settings.HF_NER_MODEL,
            payload={"inputs": truncated},
        )
        return result if isinstance(result, list) else []

    async def compute_similarity(
        self, source_sentence: str, sentences: List[str]
    ) -> List[float]:
        """
        Compute cosine similarity between a source sentence and multiple target sentences.
        Uses sentence-transformers model.

        Returns list of similarity scores (0-1).
        """
        result = await self._request(
            model=settings.HF_SIMILARITY_MODEL,
            payload={
                "inputs": {
                    "source_sentence": source_sentence[:1000],
                    "sentences": [s[:1000] for s in sentences[:10]],
                },
            },
        )
        return result if isinstance(result, list) else [0.0]

    async def chat_completion(self, prompt: str, max_tokens: int = 1500) -> str:
        """
        Generate text using Mistral chat model.
        Used for detailed ATS feedback and resume rewriting.

        Returns generated text string.
        """
        result = await self._request(
            model=settings.HF_CHAT_MODEL,
            payload={
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": max_tokens,
                    "temperature": 0.7,
                    "return_full_text": False,
                },
            },
        )

        if isinstance(result, list) and len(result) > 0:
            text = result[0].get("generated_text", "")
            logger.info(
                "Chat completion response: %d chars", len(text)
            )
            return text
        return ""

    async def chat_completion_json(self, prompt: str, max_tokens: int = 1500) -> Dict:
        """
        Generate structured JSON output from Mistral.
        Adds JSON instruction to prompt and parses the response.
        Handles markdown-fenced JSON blocks (```json ... ```).
        """
        json_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON. No markdown, no explanation, just JSON."""

        text = await self.chat_completion(json_prompt, max_tokens)

        if not text or not text.strip():
            logger.warning("Empty response from chat completion")
            return {"raw_response": ""}

        # Step 1: Strip markdown fences (```json ... ``` or ``` ... ```)
        stripped = text.strip()
        fence_pattern = re.compile(
            r'```(?:json)?\s*\n?(.*?)\n?\s*```', re.DOTALL
        )
        fence_match = fence_pattern.search(stripped)
        if fence_match:
            stripped = fence_match.group(1).strip()

        # Step 2: Try to extract JSON object
        try:
            start = stripped.find("{")
            end = stripped.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(stripped[start:end])
        except json.JSONDecodeError as e:
            logger.warning("JSON object parse failed: %s", e)

        # Step 3: Try array JSON
        try:
            start = stripped.find("[")
            end = stripped.rfind("]") + 1
            if start != -1 and end > start:
                return json.loads(stripped[start:end])
        except json.JSONDecodeError as e:
            logger.warning("JSON array parse failed: %s", e)

        logger.warning(
            "Could not parse JSON from response (first 200 chars): %.200s",
            text,
        )
        return {"raw_response": text}


# Singleton instance
hf_client = HuggingFaceClient()
