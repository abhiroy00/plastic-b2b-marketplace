"""Server-side upload validation (size, declared type and real content).

The client-supplied content type and file name are never trusted. Malware
scanning (ClamAV) is planned for Phase 3 before any document is made available;
see docs/security/security-checklist.md.
"""

from django.conf import settings
from django.core.exceptions import ValidationError

_SIGNATURES = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
}
_EXTENSIONS = {
    "application/pdf": {".pdf"},
    "image/png": {".png"},
    "image/jpeg": {".jpg", ".jpeg"},
}


def sniff_content_type(head: bytes) -> str | None:
    for content_type, signatures in _SIGNATURES.items():
        if any(head.startswith(sig) for sig in signatures):
            return content_type
    return None


def validate_upload(uploaded_file) -> str:
    """Validate an UploadedFile; return the verified content type or raise ValidationError."""
    if uploaded_file.size > settings.UPLOAD_MAX_BYTES:
        raise ValidationError("File is too large.", code="file_too_large")
    if uploaded_file.size == 0:
        raise ValidationError("File is empty.", code="file_empty")

    head = uploaded_file.read(16)
    uploaded_file.seek(0)
    real_type = sniff_content_type(head)
    if real_type is None or real_type not in settings.UPLOAD_ALLOWED_TYPES:
        raise ValidationError("Unsupported file type.", code="file_type_not_allowed")

    name = (uploaded_file.name or "").lower()
    if not any(name.endswith(ext) for ext in _EXTENSIONS[real_type]):
        raise ValidationError(
            "File extension does not match its content.", code="file_ext_mismatch"
        )
    return real_type
