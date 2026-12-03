"""Private file storage for sensitive documents (KYC, bank proofs, ...).

Separate from ``MEDIA_ROOT``: files here have no public URL and are never
served by Nginx or Django's static/media handlers. They reach a client only
through an authorised, audited API view that streams the bytes.
"""

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateFileSystemStorage(FileSystemStorage):
    def __init__(self, **kwargs):
        kwargs.setdefault("location", settings.PRIVATE_MEDIA_ROOT)
        kwargs.setdefault("base_url", None)
        super().__init__(**kwargs)


private_storage = PrivateFileSystemStorage()
