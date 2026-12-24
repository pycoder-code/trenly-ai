# Trenly

Trenly помогает персональному фитнес-тренеру работать с клиентами. Тренер пользуется веб-кабинетом, клиент бесплатно
работает через Telegram. На пилоте администратор создаёт учётные записи тренеров.

[Локальный запуск](#локальный-запуск) · [Проверка подключения клиента](#проверка-подключения-клиента) ·
[Тесты](#тесты-и-сборка) · [Разработка](#разработка-с-openspec) · [Документация](#документация)

## Что можно проверить сейчас

Администратор создаёт тренера в Django Admin. Тренер входит по телефону и паролю, копирует приглашение и отправляет его
клиенту. Клиент открывает Telegram-бота, заполняет анкету и подтверждает тренера. После сохранения анкеты тренер видит
клиента в своём списке.

Mini App пока содержит стартовый экран. В [роадмапе](docs/business/roadmap.md) запланированы следующие возможности.

| Эпик                                                                          | Результат для пользователя         |
| ----------------------------------------------------------------------------- | ---------------------------------- |
| [E3 · Занятие](https://github.com/pycoder-code/trenly-ai/issues/9)            | Расписание и ответы на напоминания |
| [E4 · Mini App](https://github.com/pycoder-code/trenly-ai/issues/21)          | Занятия и статистика посещений     |
| [E5 · Дневник питания](https://github.com/pycoder-code/trenly-ai/issues/22)   | Фото еды, ручной ввод и итог КБЖУ  |
| [E6 · Журнал тренировок](https://github.com/pycoder-code/trenly-ai/issues/23) | Ручной и голосовой ввод            |
| [E7 · Совет дня](https://github.com/pycoder-code/trenly-ai/issues/24)         | Совет ИИ-ассистента с учётом цели  |

## Структура репозитория

| Каталог                                      | Назначение                                                   |
| -------------------------------------------- | ------------------------------------------------------------ |
| [backend/](backend/)                         | Django, Django REST Framework, Django Admin и схема OpenAPI  |
| [frontend/dashboard/](frontend/dashboard/)   | Кабинет тренера на Vue 3, TypeScript, Vite, Pinia и PrimeVue |
| [frontend/miniapp/](frontend/miniapp/)       | Оболочка Telegram Mini App на Vue 3                          |
| [frontend/api-client/](frontend/api-client/) | Общий клиент API и типы TypeScript из OpenAPI                |
| [tg_bot/](tg_bot/)                           | Telegram-бот на aiogram 3 и aiogram_dialog 2                 |
| [openspec/](openspec/)                       | Спецификации, активные изменения и архив                     |
| [docs/](docs/)                               | Бизнес-требования, архитектура, API и эксплуатация           |
| [templates/](templates/)                     | Шаблоны документов                                           |

Django хранит данные в PostgreSQL. Бот обращается к Django по HTTP и хранит состояние диалога в Redis.
[Compose](compose.yaml) запускает только PostgreSQL и Redis. Приложения запускаются отдельно.

## Локальный запуск

Нужны Docker с Compose, [uv](https://docs.astral.sh/uv/) и Python 3.14. Для фронтенда проверены Node.js 24 и pnpm
12.18.0. Версия pnpm закреплена в [frontend/package.json](frontend/package.json).

Каждый блок команд начинается в корне репозитория. Для работающих серверов и бота используй отдельные терминалы. Для
проверки кабинета достаточно Django, PostgreSQL и фронтенда. Для подключения клиента понадобятся также Redis и токен
тестового бота.

### 1. Подготовить окружение

Команды для Bash сохраняют существующие файлы настроек.

```bash
test -f backend/.env || cp backend/.env.example backend/.env
test -f tg_bot/.env || cp tg_bot/.env.example tg_bot/.env
(cd backend && uv sync --locked)
(cd tg_bot && uv sync --locked)
(cd frontend && pnpm install --frozen-lockfile)
```

Сверь [настройки Django](backend/.env.example) и [настройки бота](tg_bot/.env.example). Используй отдельные значения для
`SECRET_KEY` и `BOT_SERVICE_TOKEN`. Для каждого выполни `openssl rand -hex 32`. Секреты остаются в локальных файлах
`.env`.

| Переменная              | Файл           | Значение для разработки                                 |
| ----------------------- | -------------- | ------------------------------------------------------- |
| `DEBUG`                 | `backend/.env` | `1` для локального хранения фото                        |
| `SECRET_KEY`            | `backend/.env` | Собственный ключ Django                                 |
| `DATABASE_URL`          | `backend/.env` | Адрес PostgreSQL из примера для Compose                 |
| `BOT_SERVICE_TOKEN`     | Оба файла      | Один и тот же секрет для запросов бота к Django         |
| `TELEGRAM_BOT_USERNAME` | `backend/.env` | Имя бота без `@` для ссылок-приглашений                 |
| `TELEGRAM_BOT_TOKEN`    | `tg_bot/.env`  | Токен этого бота от [BotFather](https://t.me/BotFather) |
| `TRENLY_API_URL`        | `tg_bot/.env`  | `http://localhost:8000`                                 |
| `REDIS_URL`             | `tg_bot/.env`  | `redis://localhost:6379/0`                              |

После изменения настроек перезапусти соответствующие процессы. При `DEBUG=0` Django требует настройки S3-совместимого
хранилища для фото тренеров. Параметры `OBJECT_STORAGE_*` перечислены в примере бэкенда.

### 2. Запустить хранилища и Django

```bash
docker compose up -d
docker compose ps
```

Если установлен отдельный `docker-compose`, замени `docker compose` на `docker-compose` во всех командах. Дождись
статуса `healthy` у обоих контейнеров. PostgreSQL занимает порт 5432, Redis — 6379. Compose публикует эти порты на всех
интерфейсах, Redis работает без пароля. Используй изолированное окружение для разработки и тестовые данные.

При первом запуске примени миграции и создай администратора. При последующих запусках достаточно применять новые
миграции и запускать сервер.

```bash
cd backend
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

- [Проверка API](http://127.0.0.1:8000/api/health/) возвращает `{"status": "ok"}`.
- [Схема OpenAPI](http://127.0.0.1:8000/api/schema/) описывает API кабинета и бота.
- В [Django Admin](http://127.0.0.1:8000/admin/) войди как администратор и создай активного тренера. Укажи имя, фамилию,
  телефон и пароль. Для первой локальной проверки оставь фото пустым из-за
  [ограничения отправки локальных фото](https://github.com/pycoder-code/trenly-ai/issues/10).

### 3. Запустить кабинет тренера

```bash
cd frontend
pnpm --filter dashboard dev
```

Открой адрес из вывода Vite, обычно [localhost:5173](http://localhost:5173/). Войди по телефону и паролю **тренера**.
Учётная запись администратора используется только в Django Admin. [Прокси кабинета](frontend/dashboard/vite.config.ts)
направляет `/api` и `/media` на `http://127.0.0.1:8000`.

### 4. Запустить Telegram-бота

```bash
cd tg_bot
uv run --env-file .env python bot.py
```

Бот получает обновления через polling. Для этого сценария достаточно исходящего подключения к Telegram. Оставь один
работающий экземпляр на токен. При `TelegramConflictError` проверь, где ещё запущен тот же бот.

### 5. Запустить Mini App по желанию

```bash
cd frontend
pnpm --filter miniapp dev
```

Открой адрес, который напечатает Vite для Mini App. Если кабинет уже запущен, порт будет другим.

## Проверка подключения клиента

1. В кабинете нажми «Пригласить нового клиента» и скопируй ссылку.
2. Сверь имя в `https://t.me/<имя_бота>?start=<код>` с именем тестового бота.
3. Открой ссылку из Telegram под тестовой учётной записью клиента и нажми «Запустить».
4. Пройди анкету, выбери цели и подтверди сохранение. Обнови список клиентов в кабинете тренера.

Команда `/start` без кода приглашения вызывает просьбу открыть ссылку от тренера. Если нет доступных целей, проверь их
активность в админке. Начальный каталог создают миграции. При ошибке авторизации внутреннего API сверь
`BOT_SERVICE_TOKEN` в обоих файлах.

Для остановки каждого приложения нажми `Ctrl+C` в его терминале. Затем останови хранилища из корня репозитория командой
`docker compose stop`.

## Тесты и сборка

Для тестов Django нужен PostgreSQL с правом создания тестовой базы. Пока
[тест ссылки](https://github.com/pycoder-code/trenly-ai/issues/11) ожидает имя `trenly_bot`, передаём его только
процессу тестов. Рабочее имя бота в `.env` сохраняется.

```bash
(cd backend && TELEGRAM_BOT_USERNAME=trenly_bot uv run python manage.py test --keepdb)
(cd tg_bot && uv run python -m unittest discover)
(cd frontend && pnpm --filter dashboard test)
(cd frontend && pnpm --filter api-client build)
(cd frontend && pnpm --filter dashboard build)
(cd frontend && pnpm --filter miniapp build)
```

### Обновление клиента API

Схема и типы уже хранятся в Git. После изменения API перегенерируй оба файла и проверь их diff.

```bash
(cd backend && uv run python manage.py spectacular --file ../frontend/api-client/openapi.json --format openapi-json)
(cd frontend && pnpm --filter api-client generate)
git diff -- frontend/api-client/openapi.json frontend/api-client/src/schema.d.ts
```

## Разработка с OpenSpec

Каждая задача в [GitHub Issues](https://github.com/pycoder-code/trenly-ai/issues) связана с родительским
[эпиком](docs/business/roadmap.md#эпики). Приоритеты и статусы ведём в закрытом
[проекте Trenly](https://github.com/users/pycoder-code/projects/1). В нём есть
[Roadmap](https://github.com/users/pycoder-code/projects/1/views/1),
[Backlog](https://github.com/users/pycoder-code/projects/1/views/2),
[Kanban](https://github.com/users/pycoder-code/projects/1/views/3) и
[Tech Debt](https://github.com/users/pycoder-code/projects/1/views/4).

Для изменений поведения используем [OpenSpec](https://github.com/Fission-AI/OpenSpec) 1.17.0 со схемой `spec-driven`. В
чате Cursor вызывай команды по одной. `#N` — номер дочерней Issue, `<change-id>` — имя изменения в kebab-case.

```text
/opsx-explore #N                    исследование по необходимости
/opsx-propose <change-id> #N        подготовка артефактов к ревью
/opsx-apply <change-id>             реализация после слияния предложения в main
/opsx-verify <change-id>            проверка реализации по требованиям и задачам
/opsx-commit <change-id>            локальная команда Trenly для коммита и PR реализации
/opsx-archive <change-id>           архивация после слияния и выкатки в prod
```

В `openspec/changes/<change-id>/` находятся `proposal.md`, дельты требований в `specs/`, при необходимости `design.md` и
план реализации `tasks.md`. Для правок плана используй `/opsx-update <change-id>`. Отдельная синхронизация выпущенных
требований без архивации доступна через `/opsx-sync <change-id>`.

В терминале из корня репозитория проверь активные изменения и спецификации.

```bash
openspec list --json
openspec validate --all --strict
```

Подробности — в [процессе разработки](docs/spec-driven-process.md). Инструкции для агентов есть [в корне](AGENTS.md), в
[backend](backend/AGENTS.md), [frontend](frontend/AGENTS.md) и [tg_bot](tg_bot/AGENTS.md).

## Документация

- **Продукт** — [видение](docs/business/vision.md), [бизнес-требования](docs/business/requirements.md),
  [роадмап](docs/business/roadmap.md), [глоссарий](docs/glossary.md).
- **Требования** — [спецификации OpenSpec](openspec/specs/), [нефункциональные требования](docs/nfr/).
- **Архитектура** — [C4](docs/architecture/c4/README.md), [модель данных](docs/architecture/data-model.md),
  [решения ADR](docs/architecture/adr/README.md), [интеграции](docs/architecture/integrations.md).
- **Интерфейсы и эксплуатация** — [API](docs/api/README.md), [окружения и релизы](docs/operations/).
