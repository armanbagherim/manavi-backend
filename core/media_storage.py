from pathlib import PurePosixPath
from urllib.parse import urljoin

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class LocalMediaWithRemoteImages(FileSystemStorage):
    """Optional storage for serving missing local images from a remote host."""

    image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".avif", ".bmp"}

    def url(self, name):
        local_url = super().url(name)
        remote_url = getattr(settings, "PRODUCTION_IMAGE_MEDIA_URL", "")
        if (
            settings.DEBUG
            and remote_url
            and PurePosixPath(name).suffix.lower() in self.image_extensions
            and not self.exists(name)
        ):
            relative_url = local_url.removeprefix(self.base_url)
            return urljoin(remote_url.rstrip("/") + "/", relative_url)
        return local_url
