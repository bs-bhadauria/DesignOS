import logging
from app.services.file_preprocessor import adapt_payload_for_capabilities
from .base import BaseLLM

logger = logging.getLogger(__name__)


class LLMRouter:
    """
    Router that takes an ordered list of LLMs and provides capability-aware automatic fallback.
    If the primary model fails (e.g. 429 Quota Exceeded), it adapts multimodal payloads
    and tries the next model in the chain.
    """

    def __init__(self, models: list[BaseLLM]):
        if not models:
            raise ValueError("LLMRouter requires at least one model.")
        self.models = models

    def generate(self, prompt: str | list) -> str:
        last_exception: Exception | None = None
        for i, model in enumerate(self.models):
            try:
                logger.info("Attempting generation with %s (%s)", model.__class__.__name__, model.model)
                adapted_prompt = adapt_payload_for_capabilities(prompt, model.capabilities)
                return model.generate(adapted_prompt)
            except Exception as exc:
                last_exception = exc
                logger.warning(
                    "Model %s (%s) failed: %s",
                    model.__class__.__name__,
                    model.model,
                    exc,
                )
                if i < len(self.models) - 1:
                    logger.info("Falling back to next model in router...")
                else:
                    logger.error("All models in LLMRouter failed.")
                    raise last_exception

        raise last_exception or RuntimeError("LLMRouter failed without an exception.")
