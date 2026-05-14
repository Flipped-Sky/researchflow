"""Provider factory."""

from researchflow.config import ProviderConfig
from researchflow.providers.openai_compat import OpenAICompatProvider


def make_provider(config: ProviderConfig) -> OpenAICompatProvider:
    return OpenAICompatProvider(
        api_key=config.api_key,
        base_url=config.base_url,
        model=config.model,
        timeout=config.timeout,
    )
