import io

from django.http import FileResponse, Http404
from django.views.decorators.http import require_GET

from .models import StoredFile


@require_GET
def serve_stored_file(request, path):
    """Sert un fichier média stocké en base (production)."""
    try:
        stored = StoredFile.objects.get(name=path)
    except StoredFile.DoesNotExist:
        raise Http404("Fichier introuvable.")

    content_type = stored.content_type or "application/octet-stream"
    response = FileResponse(
        io.BytesIO(bytes(stored.content)),
        content_type=content_type,
    )
    filename = path.rsplit("/", 1)[-1]
    safe_name = filename.replace('"', "")
    # Images are displayed inline (avatars/logos). Documents are downloaded as attachments.
    is_image = content_type.startswith("image/") or filename.lower().rsplit(".", 1)[-1] in {"jpg", "jpeg", "png", "webp", "gif"}
    disposition = "inline" if is_image else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{safe_name}"'
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Length"] = str(stored.size)
    return response
