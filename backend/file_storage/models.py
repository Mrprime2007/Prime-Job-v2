from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.db import models
from django.utils.encoding import filepath_to_uri


class StoredFile(models.Model):
    """Fichier média conservé en base de données.

    Ce stockage évite de dépendre d'un disque éphémère sur les hébergeurs
    gratuits (Render, Railway, etc.) et garde les CV, logos et pièces jointes
    disponibles après un redéploiement.
    """

    name = models.CharField(max_length=255, unique=True, db_index=True)
    content = models.BinaryField()
    content_type = models.CharField(max_length=120, blank=True)
    size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Fichier stocké"
        verbose_name_plural = "Fichiers stockés"

    def __str__(self):
        return self.name


class DatabaseStorage(Storage):
    """Stockage Django qui enregistre les fichiers dans la base de données."""

    def _open(self, name, mode="rb"):
        stored = StoredFile.objects.get(name=name)
        return ContentFile(bytes(stored.content), name=name)

    def _save(self, name, content):
        content.seek(0)
        data = content.read()
        content_type = getattr(content, "content_type", "") or ""
        StoredFile.objects.update_or_create(
            name=name,
            defaults={
                "content": data,
                "content_type": content_type,
                "size": len(data),
            },
        )
        return name

    def exists(self, name):
        return StoredFile.objects.filter(name=name).exists()

    def delete(self, name):
        StoredFile.objects.filter(name=name).delete()

    def size(self, name):
        return StoredFile.objects.get(name=name).size

    def url(self, name):
        base = settings.MEDIA_URL.rstrip("/")
        return f"{base}/{filepath_to_uri(name)}"

    def listdir(self, path):
        return [], []

    def get_accessed_time(self, name):
        return StoredFile.objects.get(name=name).updated_at

    def get_created_time(self, name):
        return StoredFile.objects.get(name=name).created_at
