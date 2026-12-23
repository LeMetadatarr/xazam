# Requests
<!-- agent-hint
covers: headers, recognition request, track request, other Shazam addresses
source: xazam/client.py, xazam/transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: architecture.md
-->

Shazam does not publish this interface. It can change.

## Headers

```text
X-Shazam-Platform: IPHONE
X-Shazam-AppVersion: 14.1.0
Accept: */*
Accept-Language: en-US
Accept-Encoding: gzip, deflate
User-Agent: one of a fixed list of old Android and iOS agents, chosen for each request
```

## Recognition

```text
POST https://amp.shazam.com/discovery/v5/{language}/{country}/{device}/-/tag/{uuid}/{uuid}
     ?sync=true&webv3=true&sampling=true&connected=&shazamapiversion=v3&sharehub=true&hubv5minorversion=v5.1&hidelb=true&video=v3
```

`device` is `iphone`, `android` or `web`, chosen for each request. The two UUIDs are random.

| Body field | Content |
| :--- | :--- |
| `signature.uri`, `signature.samplems` | The fingerprint of `shazamio_core` |
| `timestamp` | The value of `shazamio_core` |
| `timezone` | Always `Europe/Moscow` |
| `context`, `geolocation` | Empty objects |

The reply has `matches`, `track`, `location`, `timezone`, `timestamp` and `tagid`. `track` is there only for a match.

## Track

```text
GET https://amp.shazam.com/discovery/v5/{language}/{country}/iphone/-/track/{id}?shazamapiversion=v3&video=v3
```

An unknown id gives 204 without a body.

## Addresses that xazam does not call

No test of this repository covers these.

| Address | Content |
| :--- | :--- |
| `https://www.shazam.com/services/charts/locations` | Countries, cities and genres of the charts |
| `https://www.shazam.com/services/charts/csv/{chart_path}` | A chart as CSV, for example `top-200/world`, `top-50/{country}/{city}`, `genre/world/{genre}` |
| `https://cdn.shazam.com/shazam/v3/{language}/{country}/web/-/tracks/track-similarities-id-{id}?startFrom=&pageSize=` | Similar tracks |

`/services/amapi/v1/catalog/...` (search, artists, albums) is refused with 405, and `/services/count/v2/web/track/{id}` gives 404.

---
[← Prev](usage.md) · [Home](index.md) · [Next →](architecture.md)
