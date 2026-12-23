# AGENTS.md

xazam is an async client for Shazam.

| Path | Content |
| :--- | :--- |
| `xazam/` | The client, transport and models |
| `examples/` | Scripts that call Shazam |
| `tests/` | Offline and live tests |

Setup and tests:

```bash
uv venv
uv pip install --prerelease=allow -e ".[dev]"
.venv/bin/pytest -m "not live"
```

Rules:

- A status other than 200 raises.
- Tests and examples use made-up data.
- Never edit `xazam/version.py`.
