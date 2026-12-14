import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from app.agents.document_agent import DocumentAgent
from app.services.llm.base import BaseLLM, LLMCapabilities
from app.services.llm.router import LLMRouter
from app.services.prompt_loader import PromptLoader


class _FailingPrimaryLLM(BaseLLM):
    def __init__(self):
        super().__init__("primary-fail", LLMCapabilities(supports_images=True, supports_pdf=True))

    def generate(self, prompt):
        raise RuntimeError("429 Quota Exceeded")


class _RecordingFallbackLLM(BaseLLM):
    def __init__(self):
        super().__init__("fallback-vision", LLMCapabilities(supports_images=True, supports_pdf=False))
        self.seen_prompts = []

    def generate(self, prompt):
        self.seen_prompts.append(prompt)
        if len(self.seen_prompts) == 1:
            return '```json\n{"title": "Test Deck", "sections": []}\n```'
        if len(self.seen_prompts) == 2:
            return '<section class="slide">Overflowing Slide</section>'
        return '<section class="slide">Refined Clean Slide</section>'


class TestRouterAndWorkflow(unittest.IsolatedAsyncioTestCase):
    def test_router_fallback_adapts_image_and_pdf(self):
        primary = _FailingPrimaryLLM()
        fallback = _RecordingFallbackLLM()
        router = LLMRouter([primary, fallback])

        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
        result = router.generate([
            "Build a deck",
            {"mime_type": "image/png", "data": png_bytes, "filename": "ui.png"},
            {"mime_type": "application/pdf", "data": b"not-a-real-pdf", "filename": "spec.pdf"},
        ])

        self.assertIn("Test Deck", result)
        adapted = fallback.seen_prompts[0]
        # Image got base64 encoded for vision fallback
        self.assertTrue(any(isinstance(x, dict) and "base64" in x for x in adapted))
        # PDF was converted to a text note instead of silently dropped
        self.assertTrue(any(isinstance(x, str) and "spec.pdf" in x for x in adapted))

    async def test_workflow_visual_critic_triggers_refiner_loop(self):
        fallback = _RecordingFallbackLLM()
        router = LLMRouter([fallback])
        loader = PromptLoader()
        agent = DocumentAgent(prompt_loader=loader, llm=router, max_iterations=2)

        with patch(
            "app.agents.workflow.inspect_html_layout",
            new=AsyncMock(side_effect=[["Slide 1 has significant vertical overflow"], []]),
        ) as mock_critic:
            html = await agent.generate(
                user_prompt="Pitch deck for DesignOS",
                files=[{"mime_type": "image/png", "data": b"\x89PNG\r\n\x1a\n", "filename": "a.png"}],
            )

        self.assertEqual(mock_critic.await_count, 2)
        self.assertEqual(html, '<section class="slide">Refined Clean Slide</section>')
        # Verify Stage 2 (second LLM call) also received the multimodal image file
        self.assertTrue(any(isinstance(x, dict) and "base64" in x for x in fallback.seen_prompts[1]))


if __name__ == "__main__":
    unittest.main()
