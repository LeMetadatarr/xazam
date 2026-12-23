# Architecture

## Module Overview

```
xazam/
├── __init__.py      # Public exports: ShazamClient, ShazamScraper, ShazamTransport, RecognitionResult, Track, ...
├── client.py        # ShazamClient — high-level track identification
├── scraper.py       # ShazamScraper — raises for artist metadata
├── transport.py     # ShazamTransport — aiohttp sessions, header generation, request helpers
└── models.py        # RecognitionResult, Track, and supporting dataclasses
```

## Data Flow: Track Identification

```
Audio file (bytes)
    |
    v
shazamio_core.Recognizer.recognize_bytes()
    |
    +---> Decodes audio (mp3, wav, flac, etc.)
    +---> Generates Shazam fingerprint signature (Rust)
    |
    v
Signature { uri: "data:audio/vnd.shazam.sig;base64,...", samples: 10000, timestamp: 1234567890 }
    |
    v
ShazamClient.identify_track()
    |
    +---> Builds JSON payload: { timezone, signature, timestamp, context: {}, geolocation: {} }
    +---> Builds discovery URL: amp.shazam.com/discovery/v5/.../tag/{uuid}/{uuid}
    |
    v
ShazamTransport.request("POST", url, headers=common_headers(), json=payload)
    |
    v
Shazam API
    |
    v
JSON response -> { matches: [...], track: {...} }
```

Key design decisions:

- `shazamio_core` (Rust) is treated as a black-box fingerprint engine. The Python side never manipulates raw audio samples or signature math.
- The `timestamp` returned by `shazamio_core` is forwarded verbatim. It is **not** regenerated from `time.time()`.
- Query-string parameters (`sync`, `webv3`, `sampling`, etc.) are hard-coded to match the current mobile-app contract.

## Artist Metadata

Shazam refuses its artist catalog, so `ShazamScraper.get_artist_metadata()`
raises `NotImplementedError` without a request.

## Header Strategy

`ShazamTransport.common_headers()` returns a mobile-app persona for
`amp.shazam.com`.

## Transport Lifecycle

`ShazamTransport` is an async context manager:

```python
async with ShazamTransport() as transport:
    ...
```

On enter it creates an `aiohttp.ClientSession`. On exit it closes it. If used outside a context manager, the session is created lazily on the first request but **must** be closed manually to avoid connection leaks.

The transport exposes two helpers:

- `request(method, url, headers, **kwargs)`: JSON API wrapper. Raises on every status that is not 200.
- `get_text(url, headers, **kwargs)`: plain-text wrapper for HTML scraping.

## Models

`models.py` defines a `RecognitionResult` wrapping a `Track`, plus supporting
dataclasses for the nested parts of a Shazam response: `TrackImage`,
`TrackShare`, `TrackHub`, `HubProvider`, `TrackSection`, `SectionMetaPage`,
and `TrackMatch`. Each dataclass has a `from_dict()` classmethod that parses
the raw Shazam JSON, and `Track` adds convenience properties (`cover_art`,
`apple_music_url`, `spotify_uri`, `lyrics`, `metadata_table`,
`related_videos`) on top of the parsed fields.

`identify()` returns a typed `RecognitionResult`. `identify_track()` still
returns the raw dict for backward compatibility. See [`usage.md`](usage.md#model-reference)
for the full field reference.

## Testing Strategy

- **Live integration tests** (`tests/test_integration.py`) run against the real API with a known audio file and track id. `pytest.mark.skipif` skips them when the test audio is absent.
- **Offline tests** (`tests/test_offline.py`) replay saved and synthetic replies.

---
[← API Reference](api.md) · [Home](README.md) · [Data Products →](dataset.md)
