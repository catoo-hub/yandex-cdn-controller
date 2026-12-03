# Yandex CDN Controller

[English](README.md) · [Русский](README-RU.md) · [Operations guide (RU)](OPERATIONS-RU.md)

A Python service for managing Yandex Cloud CDN resource lifecycles, with a FastAPI control API, SQLite state, traffic tracking, Prometheus metrics, and an optional Telegram operator interface.

## Capabilities and limits

- Generation-based preparation and switching with Cloudflare DNS, Certificate Manager, and Remnawave Host integration.
- An alternative `recreate_in_place` mode that replaces a single CDN resource without requiring a custom domain.
- Health and provider-status checks, rollback commands, pause/resume, and operator notifications.
- `DRY_RUN=true` by default. HTTP 451 and provider suspension lead to `ATTENTION`, not automatic rotation.
- Retired generations are not automatically deleted. In-place recreation deletes the active resource and therefore requires a deliberate operational decision.

**Status:** implementation and mocked tests are included. Live provider contracts, account permissions, DNS behavior, and recovery procedures must be validated for your environment. No throughput or availability benchmark is claimed.

## Architecture

`src/cdn_controller/` separates the controller/state transitions, provider clients, SQLite storage, API, CLI, notifications, and Telegram bot. The two Compose services share only the authenticated control API; the Telegram container does not receive provider credentials or the Docker socket.

```mermaid
flowchart LR
    Operator --> Telegram[Telegram bot]
    Telegram --> API[Authenticated control API]
    API --> Controller[Controller and scheduler]
    CLI --> Controller
    Controller --> SQLite[(SQLite state)]
    Controller --> Providers[Yandex / Cloudflare / Remnawave]
    Controller --> Monitoring[Metrics and notifications]
```

## Setup

Use Docker Compose for deployment. For local checks, use Python 3.12+ as declared in `pyproject.toml` (the image uses Python 3.12).

```sh
git clone https://github.com/catoo-hub/yandex-cdn-controller.git
cd yandex-cdn-controller
cp config.example.yml config.yml
cp .env.example .env
```

Replace the example domains, provider IDs, and target settings in `config.yml`; the committed domains are reserved documentation examples. Set a random `CONTROLLER_TOKEN` and keep `DRY_RUN=true`. Before using Compose, place the Yandex authorized-key JSON at `secrets/yandex-authorized-key.json`, readable by container UID 10001, with restrictive host permissions. The [operations guide](OPERATIONS-RU.md) describes the key installation and required provider permissions. Do not commit credentials.

```sh
docker compose build
docker compose run --rm controller cli validate
docker compose run --rm controller cli reconcile
docker compose up -d controller
```

Configure the optional bot before starting `docker compose up -d telegram-bot`. Provider validation in dry-run does not authenticate against the live providers. Validate a staging target and recovery procedure before disabling dry-run.

## Configuration

| Variables | Purpose |
| --- | --- |
| `DRY_RUN` | Defaults to `true`; keep enabled during initial setup. |
| `CONFIG_PATH`, `DATABASE_PATH` | Config and SQLite paths; Compose supplies the expected locations through `.env.example`. |
| `CONTROLLER_TOKEN` | Bearer token for the control API. |
| `YANDEX_AUTHORIZED_KEY_FILE` | Path to the mounted authorized-key JSON. |
| `CLOUDFLARE_API_TOKEN`, `REMNAWAVE_PRIMARY_TOKEN` | Provider credentials for generation-based targets; not required for a standalone in-place target. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_IDS`, `TELEGRAM_CHAT_IDS` | Optional bot token, operator allowlist, and notification destinations. |
| `TELEGRAM_TOPIC_MAP` | Optional `chat_id:message_thread_id` mappings. |

Additional notification settings are listed in `.env.example`. The `controller-data` volume contains persistent state and must be retained during upgrades.

## Usage and checks

```sh
docker compose run --rm controller cli status
docker compose logs -f controller
```

The API exposes `/healthz`, `/readyz`, `/metrics`, and authenticated `/api/v1/status`. Compose binds port 9187 to loopback; use authenticated access for remote operation. Dangerous Telegram commands require confirmation and an allowed user ID.

To run the repository's tests, create and activate a virtual environment, then:

```sh
python -m pip install -e ".[test]"
python -m pytest
```

Tests cover clients, controller behavior, storage, models, Telegram, and traffic accounting. They are not a live cloud deployment test. See [OPERATIONS-RU.md](OPERATIONS-RU.md) for imports, rotation modes, provider credentials, staging validation, and cleanup behavior.
