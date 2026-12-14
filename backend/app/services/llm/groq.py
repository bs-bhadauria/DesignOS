import os
from groq import Groq

from app.core.config import config
from .base import BaseLLM, LLMCapabilities


class GroqLLM(BaseLLM):
    """
    Groq implementation of BaseLLM.
    Supports vision payloads when configured with a vision-capable model.
    """

    def __init__(self, model: str = "llama-3.3-70b-versatile", supports_images: bool = False):
        super().__init__(
            model=model,
            capabilities=LLMCapabilities(supports_images=supports_images, supports_pdf=False),
        )
        api_key = getattr(config.settings, "GROQ_API_KEY", os.environ.get("GROQ_API_KEY", ""))
        self.client = Groq(api_key=api_key)

    def generate(self, prompt: str | list) -> str:
        if isinstance(prompt, list):
            has_images = any(
                isinstance(item, dict) and item.get("mime_type", "").startswith("image/")
                for item in prompt
            )
            if has_images and self.capabilities.supports_images:
                content_blocks = []
                for item in prompt:
                    if isinstance(item, str) and item.strip():
                        content_blocks.append({"type": "text", "text": item})
                    elif isinstance(item, dict) and "base64" in item:
                        content_blocks.append({
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{item['mime_type']};base64,{item['base64']}"
                            },
                        })
                messages = [{"role": "user", "content": content_blocks}]
            else:
                text_content = "\n".join(item for item in prompt if isinstance(item, str))
                messages = [{"role": "user", "content": text_content}]
        else:
            messages = [{"role": "user", "content": prompt}]

        chat_completion = self.client.chat.completions.create(
            messages=messages,
            model=self.model,
        )
        return chat_completion.choices[0].message.content or ""
