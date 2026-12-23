# Уровень 3. Компоненты

Внутреннее устройство контейнеров из [уровня 2](containers.md). Слои API описаны в
[ADR 0011](../adr/0011-domain-layers.md).

## API

Домен — приложение Django в `backend/`. У тренера и клиента одни и те же пакеты: `api`, `dto`, `services`, `entities`,
`repositories`, `models`. В `models` каждая таблица — отдельный модуль, без правил в методах.

- **Компонент:** Тренер. **Ответственность:** Вход в кабинет, токен доступа, токен обновления и чтение своего имени.
  Пакет `trainers/`. **Зависит от:** База данных
- **Компонент:** Клиент. **Ответственность:** Список клиентов своего тренера. Пакет `clients/`. **Зависит от:** Тренер
- **Компонент:** Админка. **Ответственность:** Учётка тренера в Django Admin, модуль `trainers/admin.py`. **Зависит
  от:** Тренер

```mermaid
flowchart TB
    cabinet["Кабинет тренера"]
    adminUser["Администратор"]

    trainerApi["Тренер<br/>api"]
    trainerService["Тренер<br/>services"]
    trainerRepo["Тренер<br/>repositories"]
    clientApi["Клиент<br/>api"]
    clientService["Клиент<br/>services"]
    clientRepo["Клиент<br/>repositories"]
    adminPanel["Админка"]
    db["База данных"]

    cabinet --> trainerApi
    cabinet --> clientApi
    adminUser --> adminPanel
    trainerApi --> trainerService
    clientApi --> trainerApi
    clientApi --> clientService
    trainerService --> trainerRepo
    clientService --> clientRepo
    trainerRepo --> db
    clientRepo --> db
    adminPanel --> db
```

## Telegram-бот

[ADR 0006](../adr/0006-telegram-bot-aiogram.md) описывает связь бота с Django и Redis.
Правила разработки бота собраны в [tg_bot/AGENTS.md](../../../tg_bot/AGENTS.md).

- Обработчик `/start` проверяет приглашение через `OnboardingService` и открывает диалог анкеты.
- Диалог собирает ответы клиента. aiogram_dialog хранит стек окон и черновик анкеты в Redis.
- `OnboardingService` получает карточку тренера и каталог целей, проверяет выбор клиента и отправляет анкету.
- `TrenlyApi` вызывает внутренний HTTP API Django и проверяет ответы.
