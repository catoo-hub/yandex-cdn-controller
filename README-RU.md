# Yandex CDN Controller

[English](README.md) · [Русский](README-RU.md) · [Инструкция по эксплуатации](OPERATIONS-RU.md)

Python-сервис управления жизненным циклом Yandex Cloud CDN: управляющий API на FastAPI, состояние в SQLite, учёт трафика, метрики Prometheus и необязательный Telegram-интерфейс оператора.

## Возможности и ограничения

- Подготовка и переключение поколений с Cloudflare DNS, Certificate Manager и Remnawave Host.
- Режим `recreate_in_place`: замена одного CDN-ресурса без обязательного пользовательского домена.
- Проверка здоровья и статуса у провайдера, rollback, пауза/возобновление и уведомления.
- По умолчанию `DRY_RUN=true`. HTTP 451 и блокировка провайдером переводят цель в `ATTENTION`, не запускают автоматическую ротацию.
- Старые поколения автоматически не удаляются. Пересоздание на месте удаляет активный ресурс и требует осознанного решения оператора.

**Статус:** есть реализация и тесты с имитацией внешних API. Контракты настоящих провайдеров, права аккаунтов, DNS и восстановление нужно проверять для своего окружения. Замеры пропускной способности и доступности не заявляются.

## Архитектура

В `src/cdn_controller/` разделены контроллер/переходы состояний, клиенты провайдеров, SQLite, API, CLI, уведомления и Telegram-бот. Два Compose-сервиса взаимодействуют через защищённый API; бот не получает секреты провайдеров или Docker socket.

```mermaid
flowchart LR
    Operator[Оператор] --> Telegram[Telegram-бот]
    Telegram --> API[Защищённый API]
    API --> Controller[Контроллер и планировщик]
    CLI --> Controller
    Controller --> SQLite[(Состояние SQLite)]
    Controller --> Providers[Yandex / Cloudflare / Remnawave]
    Controller --> Monitoring[Метрики и уведомления]
```

## Установка

Для развёртывания используйте Docker Compose. Для локальных проверок — Python 3.12+ из `pyproject.toml`; образ использует Python 3.12.

```sh
git clone https://github.com/catoo-hub/yandex-cdn-controller.git
cd yandex-cdn-controller
cp config.example.yml config.yml
cp .env.example .env
```

Замените домены-примеры, ID провайдеров и настройки целей в `config.yml`. В репозитории используются зарезервированные демонстрационные домены. Задайте случайный `CONTROLLER_TOKEN`, оставьте `DRY_RUN=true`. Перед Compose поместите авторизованный JSON-ключ Yandex в `secrets/yandex-authorized-key.json` с доступом для UID 10001 контейнера и ограниченными правами на хосте. Установка ключа и права провайдеров описаны в [инструкции](OPERATIONS-RU.md). Не добавляйте секреты в Git.

```sh
docker compose build
docker compose run --rm controller cli validate
docker compose run --rm controller cli reconcile
docker compose up -d controller
```

Необязательный бот сначала настраивается, затем запускается через `docker compose up -d telegram-bot`. В dry-run проверка не выполняет аутентификацию у настоящих провайдеров. Перед отключением dry-run проверьте staging-цель и восстановление.

## Конфигурация

| Переменные | Назначение |
| --- | --- |
| `DRY_RUN` | По умолчанию `true`; оставьте включённым при первоначальной настройке. |
| `CONFIG_PATH`, `DATABASE_PATH` | Пути конфигурации и SQLite; нужные для Compose значения находятся в `.env.example`. |
| `CONTROLLER_TOKEN` | Bearer-токен управляющего API. |
| `YANDEX_AUTHORIZED_KEY_FILE` | Путь смонтированного авторизованного JSON-ключа. |
| `CLOUDFLARE_API_TOKEN`, `REMNAWAVE_PRIMARY_TOKEN` | Секреты для режима поколений; не нужны самостоятельной in-place цели. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_IDS`, `TELEGRAM_CHAT_IDS` | Необязательные токен бота, список операторов и получатели уведомлений. |
| `TELEGRAM_TOPIC_MAP` | Необязательные пары `chat_id:message_thread_id`. |

Остальные настройки уведомлений перечислены в `.env.example`. Том `controller-data` содержит постоянное состояние; сохраняйте его при обновлении.

## Использование и проверки

```sh
docker compose run --rm controller cli status
docker compose logs -f controller
```

API предоставляет `/healthz`, `/readyz`, `/metrics` и защищённый `/api/v1/status`. Compose привязывает порт 9187 к loopback; удалённый доступ должен быть аутентифицирован. Опасные Telegram-команды требуют подтверждения и разрешённого user ID.

Для тестов создайте и активируйте виртуальное окружение, затем:

```sh
python -m pip install -e ".[test]"
python -m pytest
```

Тесты охватывают клиентов, контроллер, хранилище, модели, Telegram и учёт трафика. Это не проверка настоящего облачного развёртывания. Импорт, режимы ротации, настройка провайдеров, staging-проверки и очистка описаны в [OPERATIONS-RU.md](OPERATIONS-RU.md).
