"""Offline tests of the client, the scraper and the models, on synthetic responses."""
import json
import pathlib
import subprocess
import sys

import aiohttp
import pytest

from xazam import RecognitionResult, ShazamClient, ShazamScraper, ShazamTransport, Track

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
    assert transport.calls[0][:2] == ("GET", "https://amp.shazam.com/discovery/v5/en-US/GB/iphone/-/track/42?shazamapiversion=v3&video=v3")


class Answer:
    """One saved reply, standing in for an aiohttp response."""

    request_info = None
    history = ()
    headers = {}
    reason = ""

    def __init__(self, status, body=""):
        self.status, self.body = status, body

    async def json(self):
        return json.loads(self.body) if self.body else None

    async def text(self):
        return self.body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class Session:
    def __init__(self, answer):
        self.answer, self.urls = answer, []

    def request(self, method, url, **kwargs):
        self.urls.append(url)
        return self.answer

    def get(self, url, **kwargs):
        return self.request("GET", url)


def transport_answering(status, body=""):
    transport = ShazamTransport()
    transport.session = Session(Answer(status, body))
    return transport


@pytest.mark.asyncio
async def test_get_track_info_reads_a_saved_reply():
    saved = (pathlib.Path(__file__).parent / "fixtures" / "track_552406075.json").read_text()
    transport = transport_answering(200, saved)
    track = await ShazamClient(transport).get_track_info("552406075")

    assert transport.session.urls[0].startswith("https://amp.shazam.com/discovery/v5/en-US/GB/iphone/-/track/552406075?")
    assert (track.title, track.artist) == ("Ale jazz!", "sanah & Vito Bambino")
    assert track.metadata_table == {"Album": "Irenka (FINAL Edition)", "Label": "Magic Records", "Released": "2021"}
    assert track.hub.apple_music_id == "1592532241"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [201, 204, 301, 404, 405, 429, 500])
async def test_a_status_that_is_not_200_raises(status):
    for call in (lambda t: ShazamClient(t).get_track_info("1"),
                 lambda t: t.get_text("https://www.shazam.com/", headers={})):
        with pytest.raises(aiohttp.ClientResponseError) as error:
            await call(transport_answering(status, "Not allowed" if status != 204 else ""))
        assert error.value.status == status


@pytest.mark.asyncio
async def test_artist_metadata_is_unavailable_and_sends_nothing():
    transport = transport_answering(200)
    with pytest.raises(NotImplementedError, match="artist"):
        await ShazamScraper(transport).get_artist_metadata("3996865")
    assert transport.session.urls == []


def test_import_leaves_the_root_logger_alone():
    code = "import logging, xazam; print(len(logging.getLogger().handlers), logging.getLogger().level)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
    assert out.split() == ["0", str(30)]


@pytest.mark.parametrize("data", [b"", b"not audio"])
def test_bytes_that_are_no_audio_raise_an_audio_error(data):
    import asyncio

    from shazamio_core import SignatureError

    from xazam import AudioError

    client = ShazamClient(FakeTransport({}))
    with pytest.raises(AudioError) as caught:
        asyncio.run(client.identify(data))
    assert isinstance(caught.value, SignatureError) and isinstance(caught.value, ValueError)
    assert str(caught.value) == str(caught.value.__cause__)
