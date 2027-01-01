# valxel-py

The Valxel platform's Python library: the code every Python component must emit exactly alike,
because a contract or a security control depends on it.

| Module | What it is | Contract |
| --- | --- | --- |
| `valxel.audit` | Who did what to which records: CloudEvents `valxel.audit.v1` to the product's audit topic, ids only; `required` refuses to answer when a record can't be published | `contracts/audit/valxel.audit.v1.schema.json` |
| `valxel.events` | Product events a feature's goal counts: a `/metrics` counter and a `product.events` summary line; refuses attributes that name a person | `product.events.v1` |
| `valxel.cohorts` | Units of work (requests, or a job's items) per flag, on and off, as `product.flag_cohorts` lines for gradual releases | `product.flag_cohorts.v1` |
| `valxel.telemetry` | ECS JSON logs with trace ids, the tracer provider from the standard OTEL variables, trace links and flush for jobs | ECS field names |

## What lives where

The platform's code in a component is sorted three ways (see the templates assessment):

- **This library**: code that must be identical everywhere, is contract- or security-critical, and
  rarely changes. A narrow, stable API.
- **Managed files** (for example `flags.py`, `errors.py`): platform code a product shouldn't change
  but should be able to read in its own repo. The Valxel SDLC keeps each copy exact.
- **Template code**: what a product is expected to change.

Code that a product might reasonably want to change doesn't belong here.

## Use

Templates pin a release tag, and a product uses one version across all its repos (the repo
standards check it):

```toml
dependencies = ["valxel[kafka,metrics] @ git+https://github.com/valxel-platform/valxel-py@v1.0.0"]
```

## Component metrics (next major version)

Pass the literal generated at G4 to `events.register(registry, metric_prefix=METRIC_PREFIX)`.
For example, `orders_worker` exports `orders_worker_events_total`. One application process
owns its counts and each registry has one prefix. Jobs can continue using `events.report()`
without a registry. Summary readers must recognize `product.events` and `product.flag_cohorts`
before deploying this version. The audit contract stays unchanged.

## Develop and release

```bash
uv sync && uv run pytest        # tests, 90% coverage floor
uv run ruff check . && uv run mypy
git tag v1.0.0 && git push origin v1.0.0
```

Semantic versioning. A breaking change is a major version, decided at a gate; patch and minor
updates reach products through the upkeep policy.
