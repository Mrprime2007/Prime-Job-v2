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

    response = FileResponse(
        io.BytesIO(bytes(stored.content)),
        content_type=stored.content_type or "application/octet-stream",
    )
    filename = path.rsplit("/", 1)[-1]
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    response["Content-Length"] = str(stored.size)
    return response
