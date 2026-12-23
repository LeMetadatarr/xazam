# xazam

`xazam` is an async Python client for the Shazam API. It uses `shazamio_core` for audio fingerprinting, and adds track identification and track metadata on top.

## Features

- **Track identification**: send audio bytes and get track metadata back.
- **Modular transport**: `ShazamTransport` handles headers and sessions. `ShazamClient` builds on top of it.

## Install

```bash
pip install -e .
# or with dev dependencies
pip install -e ".[dev]"
```

## Quick start

### Identify a track (typed API: recommended)

```python
import asyncio
from xazam import ShazamClient, ShazamTransport

async def main():
    with open("song.mp3", "rb") as f:
        audio = f.read()

    async with ShazamTransport() as transport:
        client = ShazamClient(transport)
        result = await client.identify(audio)

    if result.matched:
        track = result.track
        print(f"{track.title} — {track.subtitle}")
        print(f"Cover art: {track.cover_art}")
        print(f"Apple Music: {track.apple_music_url}")
        print(f"Spotify: {track.spotify_uri}")
    else:
        print("No match")

asyncio.run(main())
```

`identify()` raises `xazam.AudioError`, a `ValueError`, for bytes that are not audio that can be read.

### Fetch extra track metadata

After identification, query the track detail endpoint for the album, label and
release year:

```python
    extra = await client.get_track_info(track.key)
    print(extra.metadata_table)   # {'Album': '…', 'Released': '…', 'Label': '…'}
```

### Identify a track (legacy raw-dict API)

`identify_track()` still returns the raw Shazam JSON, for backward
compatibility:

```python
    result = await client.identify_track(audio)
    print(result["track"]["title"], "—", result["track"]["subtitle"])
```

### Artist metadata

Shazam refuses its artist catalog. `ShazamScraper.get_artist_metadata()` raises
`NotImplementedError` and sends no request.

## Tests

Live integration tests hit the real Shazam API. Set a custom audio file with
an environment variable:

```bash
export PYSHAZAM_TEST_AUDIO="/path/to/track.mp3"
pytest tests/test_integration.py -m live -v
```

## Architecture

| Module | Purpose |
|--------|---------|
| `client.py` | `ShazamClient`: high-level track identification |
| `scraper.py` | `ShazamScraper`: raises for artist metadata, which Shazam refuses |
| `transport.py` | `ShazamTransport`: aiohttp sessions, headers, request helpers |
| `models.py` | `RecognitionResult`, `Track`, and supporting dataclasses |

See [docs/architecture.md](docs/architecture.md) for the full data flow.

## Status

- Artist metadata is not available.
- Track identification matches audio through `shazamio_core` fingerprinting.

## Related projects

- [TigreGotico/shazam2mqtt](https://github.com/TigreGotico/shazam2mqtt): a Dockerized bridge that uses `xazam` to identify music from a microphone and publish results to MQTT.

## Documentation

- [docs/usage.md](docs/usage.md): library usage and error handling
- [docs/api.md](docs/api.md): reverse-engineered Shazam API reference
- [docs/architecture.md](docs/architecture.md): internal design and data flow
- [docs/dataset.md](docs/dataset.md): data products and their suitability for publication

## License

MIT
