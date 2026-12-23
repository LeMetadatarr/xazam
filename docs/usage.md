# Usage
<!-- agent-hint
covers: identify, get_track_info, errors, transport settings, models, artist data
source: xazam/client.py, xazam/transport.py, xazam/models.py, xazam/scraper.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

All calls are `async`. Use `ShazamTransport` with `async with`: it closes the connection at the end. Without `async with`, call `await transport.session.close()` yourself.

## Identify audio

```py
result = await client.identify(audio_bytes)
if result.matched:
    track = result.track
    print(track.title, track.artist, track.cover_art, track.apple_music_url, track.spotify_uri)
```

`identify()` returns a `RecognitionResult`. It is not matched when Shazam finds nothing. Bytes that `shazamio_core` cannot read as audio raise `xazam.AudioError`, from `identify()` and `identify_track()`. `identify_track()` returns the JSON of Shazam as a `dict`, or `{"error": ...}` when the fingerprint is empty.

## Read a track

```py
track = await client.get_track_info(result.track.key)
print(track.metadata_table)
print(track.related_videos)
```

## Errors

A status other than 200 raises `aiohttp.ClientResponseError`. An unknown track id gives 204. xazam does not repeat a request. Audio that cannot be read raises `xazam.AudioError`, which is a `ValueError` and also a `shazamio_core.SignatureError`.

```py
from aiohttp import ClientResponseError

try:
    result = await client.identify(audio_bytes)
except ClientResponseError as error:
    if error.status != 429:
        raise
    print("Shazam limits the requests")
```

## Settings

```py
ShazamTransport(language="en-US", endpoint_country="GB")
```

`language` goes into the request address and into `Accept-Language`. `endpoint_country` goes into the address. `await transport.get_text(url, headers)` reads any address with the same session and returns the text.

## Artist data

Shazam refuses its artist catalog. `ShazamScraper.get_artist_metadata()` raises `NotImplementedError` and sends no request.

## Models

| Class | Content |
| :--- | :--- |
| `RecognitionResult` | `track`, `matched`, `location`, `timezone`, `timestamp`, `tagid` |
| `Track` | `key`, `title`, `subtitle`, `url`, `genres`, `images`, `share`, `hub`, `sections`, `matches`, `confidence` |
| `TrackImage` | `coverart`, `coverarthq`, `background`, `joecolor` |
| `TrackShare` | `subject`, `text`, `href`, `image`, `twitter`, `html` |
| `TrackHub` | `type`, `displayname`, `image`, `explicit`, `providers`, `apple_music_uri`, `apple_music_id` |
| `HubProvider` | `type`, `caption`, `uri` |
| `TrackSection` | `type`, `text`, `tabname`, `metadata`, `metapages`, `youtubeurl` |
| `SectionMetaPage` | `image`, `caption` |
| `TrackMatch` | `id`, `offset`, `channel`, `timeskew`, `frequencyskew` |

`Track` also has `artist`, `cover_art`, `apple_music_url`, `spotify_uri`, `deezer_uri`, `lyrics`, `metadata_table` and `related_videos`. `confidence` is the number of matches. A track from `get_track_info()` has matches only when the reply holds them.

---
[← Prev](index.md) · [Home](index.md) · [Next →](api.md)
