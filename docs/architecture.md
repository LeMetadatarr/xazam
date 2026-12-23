# Architecture
<!-- agent-hint
covers: modules, data flow of an identification, tests
source: xazam/
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

| Module | Content |
| :--- | :--- |
| `client.py` | `ShazamClient`: identify audio, read a track |
| `transport.py` | `ShazamTransport`: connection, headers, status check |
| `models.py` | The dataclasses, each with `from_dict()` |
| `scraper.py` | `ShazamScraper`: raises for artist data |

## Identification

1. `shazamio_core` decodes the audio bytes and makes the fingerprint.
2. `identify_track()` puts the fingerprint into the request body.
3. `ShazamTransport.request()` sends it and raises for a status other than 200.
4. `identify()` turns the JSON into a `RecognitionResult`.

The connection opens on `async with`, or with the first request.

## Tests

`tests/test_offline.py` uses saved and made-up replies. `tests/test_integration.py` has the marker `live` and calls Shazam. Its audio file comes from `PYSHAZAM_TEST_AUDIO`, and a test that needs a missing file is skipped.

---
[← Prev](api.md) · [Home](index.md)
