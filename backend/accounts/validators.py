import os

from django.core.exceptions import ValidationError

ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".doc", ".docx"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 Mo


def _sniff_content_type(file_obj, allowed_exts):
    """Best-effort MIME sniffing to avoid trusting only the extension."""
    header = b""
    try:
        pos = file_obj.tell()
        header = file_obj.read(16)
        file_obj.seek(pos)
    except Exception:
        return None

    if header.startswith(b"%PDF-"):
        return ".pdf" if ".pdf" in allowed_exts else None
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg" if (".jpg" in allowed_exts or ".jpeg" in allowed_exts) else None
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png" if ".png" in allowed_exts else None
    if header.startswith(b"RIFF"):
        try:
            pos = file_obj.tell()
            head12 = file_obj.read(12)
            file_obj.seek(pos)
        except Exception:
            head12 = header
        if b"WEBP" in head12:
            return ".webp" if ".webp" in allowed_exts else None
    if header.startswith(b"PK\x03\x04"):
        return ".docx" if ".docx" in allowed_exts else None
    if header.startswith(b"\xd0\xcf\x11\xe0"):
        return ".doc" if ".doc" in allowed_exts else None
    return None


def validate_document_file(file_obj):
    """Valide l'extension, le type r?el et la taille d'un CV/document."""
    name = getattr(file_obj, "name", "") or ""
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            "Format non support?. Formats autoris?s : PDF, DOC, DOCX."
        )
    if getattr(file_obj, "size", 0) > MAX_UPLOAD_BYTES:
        raise ValidationError("Le fichier d?passe la taille maximale autoris?e de 5 Mo.")
    sniffed = _sniff_content_type(file_obj, ALLOWED_DOCUMENT_EXTENSIONS)
    if sniffed is None:
        raise ValidationError("Le contenu du fichier ne correspond pas ? un document autoris?.")
    if sniffed == ".pdf" and ext != ".pdf":
        raise ValidationError("Le contenu du fichier ne correspond pas ? son extension.")


def validate_image_file(file_obj):
    """Valide l'extension, le type r?el et la taille d'une image."""
    name = getattr(file_obj, "name", "") or ""
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Format d'image non support?. Formats autoris?s : JPG, JPEG, PNG, WEBP."
        )
    if getattr(file_obj, "size", 0) > MAX_UPLOAD_BYTES:
        raise ValidationError("L'image d?passe la taille maximale autoris?e de 5 Mo.")
    sniffed = _sniff_content_type(file_obj, ALLOWED_IMAGE_EXTENSIONS)
    if sniffed is None:
        raise ValidationError("Le contenu du fichier ne correspond pas ? une image autoris?e.")
    if sniffed == ".jpg" and ext not in {".jpg", ".jpeg"}:
        raise ValidationError("Le contenu du fichier ne correspond pas ? son extension.")
    if sniffed in {".png", ".webp"} and ext != sniffed:
        raise ValidationError("Le contenu du fichier ne correspond pas ? son extension.")
