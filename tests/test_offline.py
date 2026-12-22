"""Offline tests of the client, the scraper and the models, on synthetic responses."""
import pytest

from xazam import RecognitionResult, ShazamClient, ShazamScraper, ShazamTransport, Track
from xazam import scraper as scraper_module

TRACK = {
    "key": 42, "title": "Nothing Else Matters", "subtitle": "Metallica", "url": "https://www.shazam.com/track/42",
    "genres": {"primary": "Metal, Rock"},
    "images": {"coverart": "small.jpg", "coverarthq": "big.jpg"},
    "share": {"href": "https://shz.am/t42"},
    "hub": {"displayname": "APPLE MUSIC",
            "providers": [{"type": "SPOTIFY", "actions": [{"uri": "spotify:track:1"}]},
                          {"type": "DEEZER", "actions": [{"uri": "deezer://2"}]}],
            "actions": [{"type": "applemusicopen", "uri": "https://music.apple.com/3"}, {"type": "applemusicplay", "id": 3}]},
    "sections": [{"type": "SONG", "metadata": [{"title": "Album", "text": "Metallica"}]},
                 {"type": "LYRICS", "text": ["So close", "no matter how far"]},
                 {"type": "VIDEO", "youtubeurl": "https://youtube.example/v"}],
}


class FakeTransport(ShazamTransport):
    """Answers every request with a fixed body and records the calls."""

    def __init__(self, answer):
        super().__init__()
        self.answer, self.calls = answer, []

    async def request(self, method, url, headers, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.answer


class FakeRecognizer:
    def __init__(self, uri):
        self.uri = uri

    async def recognize_bytes(self, value):
        uri = self.uri

        class Signature:
            timestamp = 7

            class signature:
                samples = 1000

        Signature.signature.uri = uri
        return Signature


@pytest.mark.asyncio
async def test_identify_parses_a_match():
    transport = FakeTransport({"track": dict(TRACK), "matches": [{"id": "1", "offset": 1.5}], "tagid": "T"})
    client = ShazamClient(transport)
    client.core_recognizer = FakeRecognizer("data:audio/x")
    result = await client.identify(b"audio")

    assert result.matched and result.tagid == "T"
    assert (result.track.key, result.track.artist, result.track.genres) == ("42", "Metallica", ["Metal", "Rock"])
    assert (result.track.confidence, result.track.matches[0].offset) == (1, 1.5)
    method, url, kwargs = transport.calls[0]
    assert method == "POST" and url.startswith("https://amp.shazam.com/discovery/v5/en-US/GB/")
    assert kwargs["json"]["signature"] == {"uri": "data:audio/x", "samplems": 1000}


@pytest.mark.asyncio
async def test_identify_without_a_signature_sends_nothing():
    transport = FakeTransport({})
    client = ShazamClient(transport)
    client.core_recognizer = FakeRecognizer("")
    result = await client.identify(b"noise")

    assert result == RecognitionResult() and not result.matched
    assert transport.calls == []


@pytest.mark.asyncio
async def test_get_track_info_reads_the_sections():
    transport = FakeTransport(TRACK)
    track = await ShazamClient(transport).get_track_info("42")

    assert isinstance(track, Track)
    assert track.cover_art == "big.jpg"
    assert (track.spotify_uri, track.deezer_uri) == ("spotify:track:1", "deezer://2")
    assert (track.apple_music_url, track.hub.apple_music_id) == ("https://music.apple.com/3", "3")
    assert track.lyrics == "So close\nno matter how far"
    assert track.metadata_table == {"Album": "Metallica"}
    assert track.related_videos == ["https://youtube.example/v"]
    assert transport.calls[0][:2] == ("GET", "https://www.shazam.com/discovery/v5/en-US/GB/web/-/track/42?shazamapiversion=v3&video=v3")


def fake_page(html):
    """Stands in for aiohttp.ClientSession on the artist page."""

    class Response:
        status = 200

        async def text(self):
            return html

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    class Session(Response):
        def __init__(self, **kwargs):
            pass

        def get(self, url):
            return Response()

    return Session


@pytest.mark.asyncio
async def test_artist_metadata_searches_the_name_from_the_page_title(monkeypatch):
    monkeypatch.setattr(scraper_module.aiohttp, "ClientSession", fake_page("<title>Metallica - Shazam</title>"))
    answer = {"results": {"artists": {"data": [{"attributes": {"name": "Metallica"}}]}}}
    transport = FakeTransport(answer)

    assert await ShazamScraper(transport).get_artist_metadata("3996865") == answer
    assert "search?term=Metallica&" in transport.calls[0][1]


@pytest.mark.asyncio
async def test_artist_metadata_without_a_name_is_an_error(monkeypatch):
    monkeypatch.setattr(scraper_module.aiohttp, "ClientSession", fake_page("<title>Not found</title>"))
    transport = FakeTransport({})

    assert await ShazamScraper(transport).get_artist_metadata("0") == {"error": "Could not resolve artist name"}
    assert transport.calls == []
