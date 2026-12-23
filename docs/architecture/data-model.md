# Модель данных

Логическая схема доменных таблиц PostgreSQL. Диаграмма — источник правды по составу сущностей, полей и связей: любое
изменение постоянных моделей обновляет этот файл в том же изменении.

Имена сущностей совпадают с полем «В коде» в [глоссарии](../glossary.md). Таблицы Django (`auth`, `admin`, `sessions`,
`contenttypes`) здесь не показаны.

## Соглашения

Рост (`height`) хранится в сантиметрах, вес (`weight`) — в килограммах. Единицы измерения в имена полей не входят.

```mermaid
erDiagram
    Trainer ||--o{ Client : trainer
    Trainer ||--o{ RefreshToken : trainer
    Client }o--o{ Goal : goals
    Trainer {
        bigint id PK
        string phone UK
        string password
        string first_name
        string last_name
        string photo "пусто или ключ объекта"
        string invite_token UK "6 букв и цифр"
        string status "active или blocked"
        timestamptz created_at
        timestamptz updated_at
    }
    Client {
        bigint id PK
        bigint trainer_id FK
        bigint telegram_user_id UK
        string telegram_username "может быть пустым"
        string first_name
        string last_name "может быть пустым"
        string phone "может быть пустым"
        int height "может быть пустым, см"
        decimal weight "может быть пустым, кг"
        boolean active "клиент активен, по умолчанию да"
        string idempotency_key UK "может быть пустым"
        timestamptz created_at
        timestamptz updated_at
    }
    Goal {
        bigint id PK
        string name UK "код из GoalNames"
        boolean active "цель доступна для выбора"
        timestamptz created_at
        timestamptz updated_at
    }
    RefreshToken {
        bigint id PK
        bigint trainer_id FK
        string secret_hash UK
        timestamptz expires_at
        timestamptz created_at
        timestamptz updated_at
    }
```
