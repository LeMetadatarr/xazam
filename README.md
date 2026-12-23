# xazam
<!-- agent-hint
covers: what the package does, install, one example, links
source: xazam/client.py, xazam/transport.py, xazam/scraper.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

xazam is an async Python client for Shazam. It identifies a piece of audio and reads the data of a track. It needs no account or key. `shazamio_core` makes the audio fingerprint.

## Install

Python 3.11 or later.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow "xazam>=0.1.4a1"
```

## Identify a file

This code sends the fingerprint of your file to Shazam.

```py
import asyncio
from xazam import ShazamClient, ShazamTransport

async def main():
    with open("song.mp3", "rb") as f:
        audio = f.read()
    async with ShazamTransport() as transport:
        result = await ShazamClient(transport).identify(audio)
    if result.matched:
        print(result.track.title, "-", result.track.artist)

asyncio.run(main())
```

## Without the network

A transport of its own can answer with made-up data.

```python
import asyncio
from xazam import ShazamClient, ShazamTransport


class MadeUp(ShazamTransport):
    async def request(self, method, url, headers, **kwargs):
        return {"key": "1", "title": "Made Up Song", "subtitle": "Nobody",
                "sections": [{"type": "SONG", "metadata": [{"title": "Album", "text": "Made Up Album"}]}]}


async def main():
    async with MadeUp() as transport:
        track = await ShazamClient(transport).get_track_info("1")
    print(track.title, "/", track.artist)
    print(track.metadata_table)


asyncio.run(main())
```

```text
Made Up Song / Nobody
{'Album': 'Made Up Album'}
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Usage](docs/usage.md) | Calls, errors, settings, models |
| [Requests](docs/api.md) | What goes to Shazam and what comes back |
| [Architecture](docs/architecture.md) | Modules and data flow |

[Examples](examples/README.md) has scripts for one file and for a folder. [shazam2mqtt](https://github.com/TigreGotico/shazam2mqtt) publishes results to MQTT.

## Terms

You are responsible for the terms of Shazam.

## Licence

MIT.
