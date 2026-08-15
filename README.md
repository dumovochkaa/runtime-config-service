# Runtime Config Service

Я сделала этот проект, чтобы разобраться, как может быть устроена система
динамических конфигураций. Основная идея в том, что настройки сервиса можно
поменять во время его работы, не перезапуская сам сервис.

В проекте есть API на Python, PostgreSQL для хранения версий конфигов и
небольшой клиент на C++20. Клиент периодически запрашивает опубликованную
версию и применяет её, только если номер версии изменился.

## Что здесь работает

- создание сервисов;
- создание новых версий конфигурации в статусе `draft`;
- публикация выбранной версии;
- автоматический перевод предыдущей опубликованной версии в `archived`;
- получение текущего конфига по имени сервиса;
- хранение произвольных настроек в PostgreSQL через `JSONB`;
- C++20-клиент, который обновляет конфиг без перезапуска;
- сохранение последней рабочей версии, если API временно недоступен;
- запуск PostgreSQL, миграций и API через Docker Compose;
- простые тесты и сборка проекта в GitHub Actions.

## Как всё связано

```mermaid
flowchart LR
    Swagger["Swagger / пользователь"] --> API["FastAPI"]
    API --> DB[("PostgreSQL")]
    Client["C++20 client"] --> API
```

FastAPI здесь играет роль control plane: через него создаются и публикуются
конфиги. PostgreSQL хранит все версии. C++-клиент представляет сервис,
которому во время работы нужны актуальные настройки.

Порядок работы такой:

1. Для сервиса создаётся новая версия конфига.
2. Сначала она имеет статус `draft` и не видна runtime-клиентам.
3. После публикации предыдущая версия архивируется.
4. Runtime endpoint начинает возвращать новую версию.
5. C++-клиент замечает новый `version_number` и применяет новый payload.

## PostgreSQL

В базе две основные таблицы:

- `services` — сервисы, для которых хранятся настройки;
- `config_versions` — версии конфигураций.

На уровне базы заданы ограничения, которые не дают сохранить некорректное
состояние:

- имя сервиса должно быть уникальным;
- номер версии должен быть больше нуля;
- одна и та же версия не может повторяться внутри сервиса;
- payload должен быть JSON-объектом;
- статус ограничен значениями `draft`, `published` и `archived`;
- у одного сервиса не может быть две опубликованные версии одновременно.

Последнее правило реализовано частичным уникальным индексом:

```sql
CREATE UNIQUE INDEX uq_one_published_version_per_service
    ON config_versions(service_id)
    WHERE status = 'published';
```

Создание следующего номера версии и публикация защищены блокировкой
`SELECT ... FOR UPDATE`. Благодаря этому два параллельных запроса для одного
сервиса не должны одновременно изменить его состояние.

## Запуск

Для запуска нужны Docker Desktop и Docker Compose.

Сначала нужно создать `.env` из примера:

```powershell
Copy-Item .env.example .env
```

Если `.env` уже существует, повторять команду не нужно.

Запуск проекта:

```powershell
docker compose up --build -d
```

Проверить контейнеры:

```powershell
docker compose ps
```

После запуска доступны:

- Swagger: <http://127.0.0.1:8000/docs>
- проверка API: <http://127.0.0.1:8000/health>
- проверка базы: <http://127.0.0.1:8000/health/database>

Остановить проект:

```powershell
docker compose down
```

Команду `docker compose down -v` использовать не нужно, если данные базы
должны сохраниться.

## Основные endpoints

| Метод и путь | Назначение |
| --- | --- |
| `GET /health` | Проверка API |
| `GET /health/database` | Проверка соединения с PostgreSQL |
| `POST /services` | Создание сервиса |
| `POST /services/{service_id}/configs` | Создание draft-версии |
| `POST /services/{service_id}/configs/{version}/publish` | Публикация версии |
| `GET /runtime/configs/{service_name}` | Получение опубликованного конфига |

## Пример

Сначала через Swagger можно создать сервис:

```json
{
  "name": "delivery-service"
}
```

Затем создать для него конфиг:

```json
{
  "payload": {
    "delivery_price": 299,
    "free_delivery_enabled": false,
    "max_active_orders": 5
  }
}
```

После публикации версия становится доступна по адресу:

```text
GET /runtime/configs/delivery-service
```

Если создать и опубликовать следующую версию при работающем C++-клиенте,
клиент увидит изменение сам. Перезапускать его не нужно.

## C++20-клиент

Для сборки на Windows нужны CMake и компоненты C++ в Visual Studio.

```powershell
cmake -S .\runtime-client -B .\runtime-client\build -A x64
cmake --build .\runtime-client\build --config Release
```

Запуск:

```powershell
.\runtime-client\build\Release\runtime_config_client.exe
```

Пример вывода:

```text
C++ config consumer started

New config detected: none -> 5
Delivery price: 349
Free delivery: true
Max active orders: 12
```

Клиент делает запрос раз в три секунды. Если API перестаёт отвечать, процесс
не завершается и продолжает хранить последнюю успешно загруженную версию.
После восстановления API запросы продолжаются.

Для HTTP и JSON используются `cpp-httplib` и `nlohmann/json`. CMake скачивает
их автоматически во время первой сборки.

## Тесты

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Сейчас тесты проверяют health-функцию и ограничения Pydantic для имени
сервиса. В GitHub Actions отдельно запускаются Python-тесты и сборка
C++-клиента.

## Структура проекта

```text
app/                    FastAPI и работа с PostgreSQL
demo/consumer.py        простой вариант клиента на Python
migrations/             SQL-миграции
runtime-client/include/ заголовочные файлы C++
runtime-client/src/     реализация C++-клиента
tests/                  Python-тесты
.github/workflows/      CI
Dockerfile              образ Python API
docker-compose.yml      PostgreSQL, миграции и API
```

## Что можно добавить дальше

Сейчас это рабочий MVP, а не готовая production-система. Я сознательно не
стала добавлять всё подряд. Дальше проект можно развивать в нескольких
направлениях:

- авторизация и роли;
- история изменений и аудит;
- пул соединений с PostgreSQL;
- метрики и трассировка;
- интеграционные и нагрузочные тесты;
- long polling или push-обновления;
- отдельная модель для A/B-экспериментов.
