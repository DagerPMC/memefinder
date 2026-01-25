import logging
import typing as t

from bot.vision.base import VisionProvider

if t.TYPE_CHECKING:
    from bot.config import VisionConfig

log = logging.getLogger(__name__)

_provider: VisionProvider | None = None


def get_vision_provider() -> VisionProvider:
    if _provider is None:
        raise RuntimeError("Vision provider not initialized")
    return _provider


def init_vision(config: 'VisionConfig') -> None:
    global _provider

    from bot.config import VisionProviderType
    from bot.vision.gemini import GeminiVisionProvider
    from bot.vision.anthropic import AnthropicVisionProvider
    from bot.vision.openai import OpenAIVisionProvider

    providers = {
        VisionProviderType.gemini: GeminiVisionProvider,
        VisionProviderType.anthropic: AnthropicVisionProvider,
        VisionProviderType.openai: OpenAIVisionProvider,
    }

    provider_class = providers.get(config.provider)
    if provider_class is None:
        raise ValueError(f"Unknown vision provider: {config.provider}")

    log.info(f"Initializing vision provider: {config.provider}")
    _provider = provider_class(
        api_key=config.api_key,
        model=config.model,
        rate_limit=config.rate_limit,
    )
    log.info("Vision provider initialized")
