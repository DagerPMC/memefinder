from abc import ABC, abstractmethod
from dataclasses import dataclass


class VisionError(Exception):
    pass


@dataclass
class VisionResult:
    ocr: str
    description: str


class VisionProvider(ABC):
    @abstractmethod
    async def analyze_image(self, image_data: bytes) -> VisionResult:
        ...

    async def analyze_images_batch(
        self, images: list[bytes]
    ) -> list[VisionResult]:
        results = []
        for image in images:
            result = await self.analyze_image(image)
            results.append(result)
        return results
