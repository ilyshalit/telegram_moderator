# Coin Flip API

Простое API для бросания монетки на Python с использованием FastAPI и Nginx.

## Архитектура

Проект состоит из двух контейнеров:
- **coin-flip-api** - FastAPI бэкенд (порт 8000)
- **coin-flip-nginx** - Nginx фронтенд с веб-интерфейсом (порт 80)

## Возможности

- Бросить монетку один раз
- Бросить монетку несколько раз с получением статистики
- Сохранение статистики бросков в PostgreSQL
- Просмотр статистики через API
- Проверка здоровья сервиса
- Веб-интерфейс для тестирования API

## Запуск с Docker Compose

```bash
docker-compose up --build
```

Веб-интерфейс будет доступен по адресу: **http://localhost**

API напрямую доступно по адресу: **http://localhost:8000**

## Запуск с Docker

```bash
# Создание сети
docker network create coin-flip-network

# Сборка образов
docker build -t coin-flip-api .
docker build -f nginx/Dockerfile -t coin-flip-nginx .

# Запуск бэкенда
docker run -d --name coin-flip-api --network coin-flip-network -p 8000:8000 coin-flip-api

# Запуск фронтенда
docker run -d --name coin-flip-nginx --network coin-flip-network -p 80:80 coin-flip-nginx
```

## API Эндпоинты

### GET /
Информация об API и доступных эндпоинтах

### GET /flip
Бросить монетку один раз

**Пример ответа:**
```json
{
  "result": "орел",
  "message": "Монетка выпала: орел"
}
```

### GET /flip/{count}
Бросить монетку несколько раз (от 1 до 100)

**Пример запроса:** `/flip/10`

**Пример ответа:**
```json
{
  "count": 10,
  "results": ["орел", "решка", "орел", ...],
  "statistics": {
    "орел": 5,
    "решка": 5,
    "орел_percent": 50.0,
    "решка_percent": 50.0
  }
}
```

### GET /health
Проверка здоровья сервиса

**Пример ответа:**
```json
{
  "status": "healthy",
  "service": "coin-flip-api",
  "database": "connected"
}
```

### GET /stats
Получить статистику бросков монетки

**Параметры:**
- `limit` (опционально): Количество последних записей (по умолчанию 10)

**Пример запроса:** `/stats?limit=20`

**Пример ответа:**
```json
{
  "recent_records": [
    {
      "id": 1,
      "flip_count": 10,
      "orel_count": 6,
      "reshka_count": 4,
      "orel_percent": 60.0,
      "reshka_percent": 40.0,
      "results": ["орел", "решка", ...],
      "created_at": "2025-11-28T01:00:00"
    }
  ],
  "total_statistics": {
    "total_requests": 15,
    "total_flips": 150,
    "total_orels": 75,
    "total_reshkas": 75,
    "avg_orel_percent": 50.0,
    "avg_reshka_percent": 50.0
  }
}
```

## Веб-интерфейс

После запуска контейнеров доступен веб-интерфейс:
- **Веб-интерфейс:** http://localhost
- **Swagger UI:** http://localhost:8000/docs или http://localhost/docs
- **ReDoc:** http://localhost:8000/redoc или http://localhost/redoc

## Структура проекта

```
.
├── app.py                 # FastAPI бэкенд с интеграцией PostgreSQL
├── requirements.txt       # Python зависимости
├── Dockerfile            # Dockerfile для бэкенда
├── docker-compose.yml    # Docker Compose конфигурация
├── .gitignore            # Игнорируемые файлы для Git
├── nginx/
│   ├── Dockerfile        # Dockerfile для Nginx
│   └── nginx.conf        # Конфигурация Nginx
└── static/
    └── index.html        # Веб-интерфейс
```

## Технологии

- **FastAPI** - Веб-фреймворк для Python
- **PostgreSQL** - База данных для хранения статистики
- **asyncpg** - Асинхронный драйвер для PostgreSQL
- **Nginx** - Веб-сервер и reverse proxy
- **Docker** - Контейнеризация приложения
- **Uvicorn** - ASGI сервер

## База данных

Проект использует PostgreSQL для хранения статистики бросков. Таблица `coin_flip_stats` создаётся автоматически при первом запуске.

**Структура таблицы:**
- `id` - Уникальный идентификатор
- `flip_count` - Количество бросков в запросе
- `orel_count` - Количество орлов
- `reshka_count` - Количество решек
- `orel_percent` - Процент орлов
- `reshka_percent` - Процент решек
- `results` - JSON массив результатов
- `created_at` - Время создания записи

**Настройка подключения:**
Измените параметры подключения в `app.py` (переменная `DB_CONFIG`) или используйте переменные окружения.

