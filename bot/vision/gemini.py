import asyncio
import base64
import json
import logging
from typing import Any

import aiohttp

from bot.vision.base import VisionProvider, VisionResult, VisionError
from bot.vision.prompt import MEME_ANALYSIS_PROMPT

log = logging.getLogger(__name__)

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-2.0-flash"


class GeminiVisionProvider(VisionProvider):
    def __init__(
        self,
        api_key: str,
        model: str | None = None,
        rate_limit: int | None = None,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_MODEL
        self.rate_limit = rate_limit or 60  # Default 60 RPM
        self._semaphore = asyncio.Semaphore(self.rate_limit)
        self._last_request_time = 0.0

    def _build_request_body(self, image_data: bytes) -> dict[str, Any]:
        b64_image = base64.b64encode(image_data).decode("utf-8")
        return {
            "contents": [
                {
                    "parts": [
                        {"text": MEME_ANALYSIS_PROMPT},
                        {
                            "inline_data": {
                                "mime_type": "image/jpeg",
                                "data": b64_image,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 2048,
            },
        }

    def _parse_response(self, response_data: dict[str, Any]) -> VisionResult:
        try:
            text = response_data["candidates"][0]["content"]["parts"][0]["text"]
            # Handle markdown code blocks
            if text.startswith("```"):
                text = text.strip("`").removeprefix("json").strip()
            data = json.loads(text)
            return VisionResult(
                ocr=data.get("ocr", ""),
                description=data.get("description", ""),
            )
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            log.error(f"Failed to parse Gemini response: {response_data}")
            raise VisionError(f"Failed to parse Gemini response: {e}")

    async def analyze_image(self, image_data: bytes) -> VisionResult:
        url = GEMINI_API_URL.format(model=self.model)
        body = self._build_request_body(image_data)

        async with self._semaphore:
            async with aiohttp.ClientSession() as session:
                while True:
                    async with session.post(
                        url,
                        json=body,
                        params={"key": self.api_key},
                        headers={"Content-Type": "application/json"},
                    ) as resp:
                        if resp.status == 429:
                            log.warning("Gemini API rate limited (429), waiting 60 seconds...")
                            await asyncio.sleep(60)
                            continue
                        if resp.status != 200:
                            error_text = await resp.text()
                            raise VisionError(f"Gemini API error {resp.status}: {error_text}")
                        response_data = await resp.json()
                        return self._parse_response(response_data)

    async def analyze_images_batch(
        self, images: list[bytes]
    ) -> list[VisionResult | Exception]:
        tasks = [self.analyze_image(img) for img in images]
        return await asyncio.gather(*tasks, return_exceptions=True)
