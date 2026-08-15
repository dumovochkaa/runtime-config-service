# Runtime Config Service

Небольшой сервис для хранения и обновления конфигов без перезапуска приложения.

Я сделала его на Python и PostgreSQL. Ещё здесь есть клиент на C++20, который
раз в несколько секунд проверяет, не появилась ли новая версия настроек.

## Что умеет

- создавать сервисы;
- создавать несколько версий конфига;
- хранить новые версии как черновики;
- публиковать нужную версию;
- архивировать предыдущую версию после публикации новой;
- отдавать клиенту только опубликованный конфиг;
- продолжать работу с последним полученным конфигом, если API временно упал.

Конфиги хранятся в PostgreSQL в формате JSONB.

## Стек

- Python 3.13
- FastAPI
- PostgreSQL 16
- Docker Compose
- C++20
- CMake

## Запуск

Нужен установленный Docker Desktop.

Создать файл с настройками:

```powershell
Copy-Item .env.example .env
```

Если `.env` уже есть, эту команду выполнять не нужно.

Запустить проект:

```powershell
docker compose up --build -d
```

Проверить контейнеры:

```powershell
docker compose ps
```

После запуска Swagger будет доступен здесь:

<http://127.0.0.1:8000/docs>

Проверка соединения с базой:

<http://127.0.0.1:8000/health/database>

Остановить проект:

```powershell
docker compose down
```

## Как проверить обновление конфига

В Swagger нужно:

1. Создать сервис через `POST /services`.
2. Создать для него конфиг через `POST /services/{service_id}/configs`.
3. Опубликовать версию через
   `POST /services/{service_id}/configs/{version_number}/publish`.

Пример конфига:

```json
{
  "payload": {
    "delivery_price": 299,
    "free_delivery_enabled": false,
    "max_active_orders": 5
  }
}
```

Опубликованную версию можно получить через:

```text
GET /runtime/configs/delivery-service
```

## C++-клиент

Сборка на Windows:

```powershell
cmake -S .\runtime-client -B .\runtime-client\build -A x64
cmake --build .\runtime-client\build --config Release
```

Запуск:

```powershell
.\runtime-client\build\Release\runtime_config_client.exe
```

Когда публикуется новая версия, клиент видит её без перезапуска:

```text
New config detected: 4 -> 5
Delivery price: 349
Free delivery: true
Max active orders: 12
```

## Тесты

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Структура проекта

```text
app/             Python API
migrations/      SQL-миграции
runtime-client/  C++20-клиент
tests/           тесты
```

Пока это MVP. В дальнейшем сюда можно добавить авторизацию, аудит изменений,
метрики и A/B-эксперименты.
