# Trenly

Trenly — сервис, который упрощает работу персонального фитнес-тренера с клиентами. Клиент бесплатно работает через
Telegram. Тренера заводит администратор. Пользователи находятся в России.

Подробнее — в [видении продукта](docs/business/vision.md).

## Как ведётся разработка

Разработка ведётся по спецификациям с помощью [OpenSpec](https://github.com/Fission-AI/OpenSpec): сначала согласуются
требования, затем ИИ-агент и разработчики реализуют их по задачам.

```text
/opsx:propose <change-id>   предложение: требования, дизайн, задачи
feature/<change-id>         ветка от main перед реализацией
/opsx:apply                 реализация по задачам
/opsx:commit                коммит и pull request в main
/opsx:archive               после выкатки требования попадают в openspec/specs/
```

Процесс целиком — в [docs/spec-driven-process.md](docs/spec-driven-process.md), правила для ИИ-агентов — в
[AGENTS.md](AGENTS.md).

## Технологии

- **Часть:** Бэкенд (API, админка, интеграции). **Технологии:** Python, Django, Django REST Framework, drf-spectacular
  ([ADR 0005](docs/architecture/adr/0005-tech-stack.md))
- **Часть:** Telegram-бот. **Технологии:** aiogram 3 и aiogram_dialog 2, отдельное приложение, связь с API по HTTP
  ([ADR 0006](docs/architecture/adr/0006-telegram-bot-aiogram.md))
- **Часть:** База данных. **Технологии:** PostgreSQL ([ADR 0005](docs/architecture/adr/0005-tech-stack.md))
- **Часть:** Состояния диалога бота. **Технологии:** Redis
  ([ADR 0006](docs/architecture/adr/0006-telegram-bot-aiogram.md))
- **Часть:** Админка. **Технологии:** Django Admin ([ADR 0005](docs/architecture/adr/0005-tech-stack.md))
- **Часть:** Кабинет тренера. **Технологии:** Vue 3, TypeScript, Vite, PrimeVue, Pinia
  ([ADR 0005](docs/architecture/adr/0005-tech-stack.md))
- **Часть:** Хранение фото. **Технологии:** Yandex Object Storage
  ([ADR 0002](docs/architecture/adr/0002-photo-storage.md))
- **Часть:** Распознавание КБЖУ. **Технологии:** OpenRouter; модель не зафиксирована
  ([ADR 0004](docs/architecture/adr/0004-macros-recognition-openrouter.md))
- **Часть:** Канал клиента. **Технологии:** Telegram Bot API

## Структура репозитория

Монорепозиторий ([ADR 0003](docs/architecture/adr/0003-monorepo.md)):

```text
trenly-ai/
├── docs/          документация
├── openspec/      функциональные требования и изменения в работе
├── backend/       Django: API, интеграции, админка
├── frontend/      Vue: кабинет тренера, оболочка Mini App и клиент API
├── tg_bot/        aiogram 3 и aiogram_dialog 2: подключение клиента в Telegram
├── templates/     шаблоны документов
└── AGENTS.md      правила для ИИ-агентов
```

## Локальный запуск бэкенда

Нужны [uv](https://docs.astral.sh/uv/) и Docker Compose. Compose поднимает PostgreSQL для API и Redis для незавершённого
шага чата бота. Django к Redis не подключается: состояния диалога читает и пишет только `tg_bot/`
([ADR 0006](docs/architecture/adr/0006-telegram-bot-aiogram.md)). Из корня:

```bash
docker-compose up -d
cp backend/.env.example backend/.env
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Если установлен плагин Compose V2, хранилища поднимает `docker compose up -d`. Redis слушает `localhost:6379` без пароля
— только для локального запуска.

Приложение слушает http://127.0.0.1:8000. `GET /api/health/` возвращает `{"status": "ok"}`, `GET /api/schema/` —
документ OpenAPI. Админка: http://127.0.0.1:8000/admin/.

## Локальный запуск Telegram-бота

Боту нужны запущенные Django и Redis. Из корня репозитория:

```bash
cd tg_bot
uv sync
cp .env.example .env
```

В `tg_bot/.env` задайте `TELEGRAM_BOT_TOKEN` и тот же `BOT_SERVICE_TOKEN`, что в `backend/.env`. Для ссылки из кабинета
задайте `TELEGRAM_BOT_USERNAME` в `backend/.env`. Запустите бота из каталога `tg_bot`:

```bash
uv run --env-file .env python bot.py
```

Миграции Django заполняют каталог стандартными целями. В Django Admin можно управлять каталогом и активностью целей.
При отсутствии активных целей анкета останавливается на выборе целей. [Контракт API бота](docs/api/README.md)

## Локальный запуск Mini App

Нужны Node.js и pnpm 12. Если команда `pnpm` не находится, один раз включите её через Corepack, он идёт вместе с Node:
`corepack enable`. Из корня:

```bash
cd frontend
pnpm install
```

Клиент API генерируется из схемы Django. Схему снимают из `backend/`, типы — из `frontend/`:

```bash
cd backend
uv run python manage.py spectacular --file ../frontend/api-client/openapi.json --format openapi-json
cd ../frontend
pnpm --filter api-client generate
```

Запуск оболочки:

```bash
cd frontend
pnpm --filter miniapp dev
```

Сборка оболочки:

```bash
cd frontend
pnpm --filter miniapp build
```

## Локальный запуск кабинета

Тот же `pnpm install` из `frontend/`. Кабинет проксирует `/api` и `/media` на Django по адресу http://127.0.0.1:8000,
поэтому бэкенд должен быть уже запущен.

```bash
cd frontend
pnpm --filter dashboard dev
```

Сборка кабинета:

```bash
cd frontend
pnpm --filter dashboard build
```

## Документация

| Документ                                           | Что внутри                                            |
| -------------------------------------------------- | ----------------------------------------------------- |
| [Видение](docs/business/vision.md)                 | Суть продукта, роли, цели, границы                    |
| [Бизнес-требования](docs/business/requirements.md) | BR-001–BR-011. Роадмап покрывает BR-001–BR-006        |
| [Роадмап](docs/business/roadmap.md)                | Эпики и порядок реализации                            |
| [Глоссарий](docs/glossary.md)                      | Термины и имена сущностей в коде                      |
| [Функциональные требования](openspec/specs)        | Спецификации OpenSpec                                 |
| [C4-модель](docs/architecture/c4/README.md)        | Архитектура: контекст, контейнеры, компоненты, код    |
| [Модель данных](docs/architecture/data-model.md)   | Логическая схема PostgreSQL, диаграмма `erDiagram`    |
| [ADR](docs/architecture/adr/README.md)             | Архитектурные решения                                 |
| [Интеграции](docs/architecture/integrations.md)    | Внешние системы                                       |
| [Нефункциональные требования](docs/nfr)            | Безопасность, персональные данные, производительность |
| [API](docs/api/README.md)                          | API-контракты                                         |
| [Эксплуатация](docs/operations)                    | Окружения, релизы, runbooks                           |

## Как связаны документы

```text
Бизнес-требование (BR-xxx)       docs/business/requirements.md
        │  «зачем»
        ▼
Функциональные требования         openspec/specs/<capability>/spec.md
        │  «что делает система»
        ▼
Изменение                         openspec/changes/<change-id>/
        │  «как реализуем: design.md, tasks.md»
        ▼
Код                               backend/, frontend/, tg_bot/
```
