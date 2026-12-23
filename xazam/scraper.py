from .transport import ShazamTransport


class ShazamScraper:
    def __init__(self, transport: ShazamTransport):
        self.transport = transport

    async def get_artist_metadata(self, artist_id: str):
        """Not available: Shazam no longer serves artist data to this client.

        Raises:
            NotImplementedError: always. No request is sent.
        """
        raise NotImplementedError(
            "Shazam refuses its artist catalog (HTTP 405), so there is no "
            "artist data to read")
