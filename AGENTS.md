# ZayMCP

An MCP server for Ansys Zemax OpticStudio 2024 R2. Another release is a separate change.

Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup, naming, docstrings, tool descriptions, editor rows, and submission. Read accepted records in `docs/adr` before changing the interface, process model, or external behavior; reverse one with a new record.

## Commands

- `uv sync` — environment in `.venv` (Python 3.12+). Run it after changing the project version or dependencies. Never edit `uv.lock` by hand.
- `uv run zaymcp` — serve; needs an OpticStudio window waiting on Interactive Extension.
- `uv run ruff check .` — lint; `uv run ruff format .` — format (single quotes).
- `uv run sphinx-build -W -b html docs/sphinx/source docs/sphinx/build/html` — docs; Windows only.
- `uv run python script/clean_examples.py` — remove Zemax files an example wrote into `examples/`.

## Verifying

No test suite. Call the affected tool from an MCP host attached to a live OpticStudio 2024 R2 session, starting from `examples/001-simple-singlet.md`. If you could not, report the change as unverified.

## Layout

Tools live in `src/zaymcp/tools`, implementations at the same path in `src/zaymcp/zosapi`, following the ribbon group with the window or analysis as leaf.

- `server.py` — module-level `server`, connection, `read()`.
- `tools/...` — one tool per module, `@server.tool()`. `tools.load()` imports every module at startup; an underscore module is a helper and is skipped.
- `zosapi/session.py` — the connection and the single STA thread; all ZOS-API calls go through it.
- `zosapi/model/` — shared read/write model for editor tools.
- `build/`, `dist/`, `src/zaymcp.egg-info` — generated and stale; edit `src/`.

## OpticStudio

- ZOS-API is COM: call it only on the STA thread that created the application; keep application access inside `zosapi` and non-public.
- One connection at a time. When OpticStudio cannot answer, the session drops and the next call reconnects, which needs the Interactive Extension dialog waiting.
- `OPTICSTUDIO_DIRECTORY` overrides installation discovery; never hard-code a path.
- Never state OpticStudio behavior, names, units, or defaults from memory; consult the 2024 R2 user guide if a local copy exists, and say so if not.
