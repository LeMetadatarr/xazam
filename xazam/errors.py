"""The errors of this package."""
from shazamio_core import SignatureError


class AudioError(SignatureError, ValueError):
    """The bytes are not audio that can be read.

    It is also ``shazamio_core.SignatureError``, which was raised before.
    """
