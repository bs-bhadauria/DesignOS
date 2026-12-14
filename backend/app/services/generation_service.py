import re
import uuid
import filetype

from app.agents.document_agent import DocumentAgent
from app.core.config import config
from app.schemas.generate import GenerateResponse

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class UploadValidationError(Exception):
    """Raised when user prompt or uploaded files fail security validation."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def sanitize_prompt(prompt: str) -> str:
    """Strip unsafe control characters and enforce prompt length bounds."""
    cleaned = _CONTROL_CHARS_RE.sub("", prompt or "").strip()
    if not cleaned:
        raise UploadValidationError("Prompt cannot be empty.", status_code=400)
    if len(cleaned) > config.settings.MAX_PROMPT_LENGTH:
        raise UploadValidationError(
            f"Prompt exceeds maximum length of {config.settings.MAX_PROMPT_LENGTH} characters.",
            status_code=400,
        )
    return cleaned


def validate_file_bytes(content: bytes, filename: str | None) -> str:
    """Verify file size and magic bytes against allowed MIME types."""
    if not content:
        raise UploadValidationError(f"Uploaded file '{filename or 'unknown'}' is empty.", status_code=400)

    if len(content) > config.settings.MAX_FILE_SIZE_BYTES:
        max_mb = config.settings.MAX_FILE_SIZE_BYTES // (1024 * 1024)
        raise UploadValidationError(
            f"File '{filename or 'unknown'}' exceeds maximum size of {max_mb}MB.",
            status_code=413,
        )

    detected = filetype.guess(content)
    if detected is None or detected.mime not in ALLOWED_MIME_TYPES:
        raise UploadValidationError(
            f"Unsupported or invalid file content for '{filename or 'unknown'}'. Only PDF, PNG, JPEG, and WEBP are allowed.",
            status_code=415,
        )
    return detected.mime


class GenerationService:
    """
    Coordinates document generation.

    Dependencies are injected from the outside.
    """

    def __init__(
        self,
        agent: DocumentAgent,
    ):
        self.agent = agent

    async def generate(
        self,
        prompt: str,
        files: list = None,
    ) -> GenerateResponse:
        clean_prompt = sanitize_prompt(prompt)

        parsed_files = []
        if files:
            if len(files) > config.settings.MAX_UPLOAD_FILES:
                raise UploadValidationError(
                    f"Too many files uploaded. Maximum allowed is {config.settings.MAX_UPLOAD_FILES}.",
                    status_code=400,
                )

            total_bytes = 0
            for file in files:
                content = await file.read()
                total_bytes += len(content)
                if total_bytes > config.settings.MAX_TOTAL_UPLOAD_BYTES:
                    max_total_mb = config.settings.MAX_TOTAL_UPLOAD_BYTES // (1024 * 1024)
                    raise UploadValidationError(
                        f"Total upload size exceeds {max_total_mb}MB.",
                        status_code=413,
                    )

                verified_mime = validate_file_bytes(content, getattr(file, "filename", None))
                parsed_files.append({
                    "mime_type": verified_mime,
                    "data": content,
                    "filename": getattr(file, "filename", "file"),
                })

        html = await self.agent.generate(
            user_prompt=clean_prompt,
            files=parsed_files,
        )

        return GenerateResponse(
            success=True,
            request_id=str(uuid.uuid4()),
            status="completed",
            html=html,
        )