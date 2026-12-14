import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from app.services.generation_service import (
    UploadValidationError,
    sanitize_prompt,
    validate_file_bytes,
)
from app.services.html_sanitizer import render_prompt_template, sanitize_generated_html


class TestSecurityValidation(unittest.TestCase):
    def test_sanitize_prompt_strips_control_chars_and_rejects_empty(self):
        self.assertEqual(sanitize_prompt("  Hello\x00World\x07  "), "HelloWorld")
        with self.assertRaises(UploadValidationError):
            sanitize_prompt("   \x00  ")

    def test_validate_file_bytes_magic_bytes(self):
        # Minimal valid PNG header
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        self.assertEqual(validate_file_bytes(png_bytes, "sketch.png"), "image/png")

        # Spoofed .png containing plain text / script
        with self.assertRaises(UploadValidationError) as ctx:
            validate_file_bytes(b"#!/bin/sh\necho pwned", "fake.png")
        self.assertEqual(ctx.exception.status_code, 415)

    def test_sanitize_generated_html_removes_dangerous_elements(self):
        dirty = (
            "<html><body>"
            "<iframe src='https://evil.com'></iframe>"
            "<form action='https://phish.com'><input /></form>"
            "<a href='javascript:alert(1)'>Click</a>"
            "<section class='slide'>Safe Slide</section>"
            "<script>let currentSlide = 0;</script>"
            "</body></html>"
        )
        cleaned = sanitize_generated_html(dirty)
        self.assertNotIn("<iframe", cleaned)
        self.assertNotIn("<form", cleaned)
        self.assertNotIn("javascript:", cleaned)
        self.assertIn("Safe Slide", cleaned)
        self.assertIn("let currentSlide = 0;", cleaned)

    def test_render_prompt_template_single_pass_prevents_collision(self):
        template = "User: {{user_prompt}} | Outline: {{json_outline}}"
        rendered = render_prompt_template(
            template,
            {
                "user_prompt": "Inject {{json_outline}} here",
                "json_outline": '{"title":"Deck"}',
            },
        )
        self.assertEqual(
            rendered,
            'User: Inject {{json_outline}} here | Outline: {"title":"Deck"}',
        )


if __name__ == "__main__":
    unittest.main()
