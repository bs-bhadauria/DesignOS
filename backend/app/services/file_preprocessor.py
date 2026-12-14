import base64
import io
import logging
from typing import Any

from app.services.llm.base import LLMCapabilities

logger = logging.getLogger(__name__)

_MAX_EXTRACTED_PDF_CHARS = 12000


def extract_pdf_text(data: bytes) -> str:
    """Best-effort PDF text extraction for models without native PDF support."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages = []
        for idx, page in enumerate(reader.pages):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append(f"[Page {idx + 1}]\n{text}")
        combined = "\n\n".join(pages).strip()
        if len(combined) > _MAX_EXTRACTED_PDF_CHARS:
            combined = combined[:_MAX_EXTRACTED_PDF_CHARS] + "\n...[truncated]"
        return combined
    except Exception as exc:
        logger.warning("PDF text extraction fallback failed: %s", exc)
        return ""


def adapt_payload_for_capabilities(
    prompt: str | list[Any],
    capabilities: LLMCapabilities,
) -> list[Any] | str:
    """
    Adapt a multimodal prompt list to match the target LLM's capabilities.
    - Native PDF+Image models receive raw dict parts unchanged.
    - Non-PDF models receive extracted PDF text appended as text context.
    - Non-image models receive a placeholder note instead of silently dropping files.
    """
    if not isinstance(prompt, list):
        return prompt

    adapted: list[Any] = []
    for item in prompt:
        if isinstance(item, dict) and "data" in item and "mime_type" in item:
            mime_type = item["mime_type"]
            filename = item.get("filename", "attachment")
            data = item["data"]

            if mime_type == "application/pdf":
                if capabilities.supports_pdf:
                    adapted.append(item)
                else:
                    extracted = extract_pdf_text(data)
                    if extracted:
                        adapted.append(f"\n[Extracted text from PDF '{filename}']:\n{extracted}\n")
                    else:
                        adapted.append(f"\n[Attached PDF '{filename}' could not be parsed as text.]\n")
            elif mime_type.startswith("image/"):
                if capabilities.supports_images:
                    adapted.append({
                        **item,
                        "base64": base64.b64encode(data).decode("ascii"),
                    })
                else:
                    adapted.append(f"\n[Attached image '{filename}' ({mime_type}) — model is text-only.]\n")
        else:
            adapted.append(item)

    return adapted
