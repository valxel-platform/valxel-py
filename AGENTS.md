# Working on valxel-py

The platform library every Python template depends on. Read README.md's table first.

- Commands: `uv sync`, `uv run pytest`, `uv run ruff check . && uv run ruff format --check .`, `uv run mypy`.
- Every public function is used by templates: changing a signature, a log line's format or a
  contract field is a breaking change (major version). Prefer adding.
- No PHI, tokens or people in anything this library emits: events refuse personal attributes,
  audit records carry ids only. Keep those checks.
- Nothing here may know a product, a template or a component's package name.
- Imports of optional dependencies (confluent-kafka, prometheus-client, FastAPI instrumentation)
  stay inside the function that needs them.
