import asyncio
import base64
import json
import logging
from typing import Any

import aiohttp

from bot.vision.base import VisionProvider, VisionResult, VisionError
from bot.vision.prompt import MEME_ANALYSIS_PROMPT

log = logging.getLogger(__name__)

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-4-20250514"


class AnthropicVisionProvider(VisionProvider):
    def __init__(
        self,
        api_key: str,
        model: str | None = None,
        rate_limit: int | None = None,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_MODEL
        self.rate_limit = rate_limit or 50
        self._semaphore = asyncio.Semaphore(self.rate_limit)

    def _build_request_body(self, image_data: bytes) -> dict[str, Any]:
        b64_image = base64.b64encode(image_data).decode("utf-8")
        return {
            "model": self.model,
            "max_tokens": 1024,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": b64_image,
                            },
                        },
                        {
                            "type": "text",
                            "text": MEME_ANALYSIS_PROMPT,
                        },
                    ],
                }
            ],
        }

    def _parse_response(self, response_data: dict[str, Any]) -> VisionResult:
        try:
            text = response_data["content"][0]["text"]
            # Handle markdown code blocks
            if text.startswith("```"):
                text = text.strip("`").removeprefix("json").strip()
            data = json.loads(text)
            return VisionResult(
                ocr=data.get("ocr", ""),
                description=data.get("description", ""),
            )
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise VisionError(f"Failed to parse Anthropic response: {e}")

    async def analyze_image(self, image_data: bytes) -> VisionResult:
        body = self._build_request_body(image_data)

        async with self._semaphore:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    ANTHROPIC_API_URL,
                    json=body,
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                    },
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise VisionError(f"Anthropic API error {resp.status}: {error_text}")
                    response_data = await resp.json()
                    return self._parse_response(response_data)

    async def analyze_images_batch(
        self, images: list[bytes]
    ) -> list[VisionResult]:
        tasks = [self.analyze_image(img) for img in images]
        return await asyncio.gather(*tasks)
