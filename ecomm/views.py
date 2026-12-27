from pathlib import Path

from django.core.files.storage import default_storage
from django.db import DatabaseError
from django.http import FileResponse, Http404, HttpResponse
from django.utils.log import log_response
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from products.models import Product


@never_cache
@require_safe
def health(request):
    """An empty, migrated shop is healthy. Do not expose database diagnostics."""
    try:
        Product.objects.exists()
    except DatabaseError as error:
        response = HttpResponse(status=503)
        log_response("Database health check failed", response=response, request=request, exception=error)
        return response
    return HttpResponse("ok", content_type="text/plain")


@require_safe
def catalogue_photo(request, folder, filename):
    """Serve staff-uploaded raster images only, separate from static assets."""
    types = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    content_type = types.get(Path(filename).suffix.lower())
    if folder not in {"products", "brands"} or not content_type or "\\" in filename:
        raise Http404
    try:
        photo = default_storage.open(f"{folder}/{filename}", "rb")
    except (FileNotFoundError, IsADirectoryError):
        raise Http404
    response = FileResponse(photo, content_type=content_type)
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["X-Content-Type-Options"] = "nosniff"
    return response
