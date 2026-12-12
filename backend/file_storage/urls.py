from django.urls import path

from .views import serve_stored_file

urlpatterns = [
    path("<path:path>", serve_stored_file, name="serve-stored-file"),
]
