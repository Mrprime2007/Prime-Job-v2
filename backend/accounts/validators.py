import os
from django.core.exceptions import ValidationError

ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".doc", ".docx"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 Mo


def validate_document_file(file_obj):
    """Valide l'extension et la taille d'un CV ou document justificatif."""
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            "Format non supporté. Formats autorisés : PDF, DOC, DOCX."
        )
    if file_obj.size > MAX_UPLOAD_BYTES:
        raise ValidationError("Le fichier dépasse la taille maximale autorisée de 5 Mo.")


def validate_image_file(file_obj):
    """Valide l'extension et la taille d'une image de profil ou logo."""
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Format d'image non supporté. Formats autorisés : JPG, JPEG, PNG, WEBP."
        )
    if file_obj.size > MAX_UPLOAD_BYTES:
        raise ValidationError("L'image dépasse la taille maximale autorisée de 5 Mo.")
