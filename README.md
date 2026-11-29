# Order Processing — Часть 2: Backend (FastAPI)

Учебный модуль: приватный API для заявок «тёплых» клиентов, поведенческих метрик и админ-конфига (услуги с диапазонами цен).  
Данные хранятся в PostgreSQL на том же сервере; снаружи API доступен **только через Nginx**.

> Часть 1 — инфраструктура (Docker, Nginx, Postgres, Registry).  
> Часть 3 — frontend (форма, сборка `npm run build`).

## Соответствие заданию (часть 2 / блок «Подготовка и Бэкенд»)

| Требование | Как закрыто |
|------------|-------------|
| Контейнеры backend и БД запущены и видят друг друга | Сервисы `backend` и `postgres` в `docker-compose.yml`, общая сеть `internal` (+ `edge` у backend для Nginx). Имена хостов: `postgres`, `backend` |
| Backend не торчит наружу напрямую | У `backend` **нет** `ports:`, только `expose: 8000`. С хоста/интернета порт 8000 недоступен |
| Доступ к API через Nginx | `location /api/` и `/health` (и временно `/docs`) проксируют на `backend:8000` |
| Модели + SQL + CRUD | В `models/`: класс модели с SQL в docstring и класс `*CRUD` в том же файле |
| Роуты FastAPI на CRUD | В `routes/`: отдельный роутер на модель; в `main.py` всё подключается к `/api` |
| Драйвер PostgreSQL | `core/db.py` — параметры из env compose (`POSTGRES_*`) |
| Услуги с разными диапазонами цен | В `admin_config.services[]`: `name`, `price_min`, `price_max`. Создание через Swagger `POST /api/admin-config/services` или `POST /api/admin-config/services/seed-demo` |
| GET отдаёт список услуг | `GET /api/admin-config/services` и поле `services` в `GET /api/admin-config` |
| Swagger для ручной проверки | `http://<SERVER>:8080/docs` (через Nginx) |

## Три таблицы

### 1. `leads` — заявка
Контакты (ФИО, phone, email), бизнес, задача, бюджет, способ/время связи, комментарий. PK: `id`.

### 2. `lead_behaviors` — поведение на странице (1:1)
PK/FK `lead_id` → `leads.id`: время на странице, клики, зоны курсора, возвраты, `raw_metrics` (JSON).

### 3. `admin_config` — настройки UI (одна строка, `id = 1`)
- `services` — JSON-массив услуг `{id, name, price_min, price_max, …}`
- `budget_min` / `budget_max` — общий fallback-диапазон

## Структура

```
backend/
  core/db.py              # подключение к Postgres, init таблиц
  models/
    lead.py               # Lead + LeadCRUD
    lead_behavior.py      # LeadBehavior + LeadBehaviorCRUD
    admin_config.py       # AdminConfig + AdminConfigCRUD
  routes/
    lead.py
    lead_behavior.py
    admin_config.py
  main.py                 # FastAPI app + lifespan init
  Dockerfile
  requirements.txt
```

## Основные эндпоинты

База (снаружи): `http://<SERVER_IP>:8080`

| Метод | Путь | Назначение |
|-------|------|------------|
| GET | `/health` | healthcheck |
| GET | `/docs` | Swagger UI |
| GET/PUT/DELETE | `/api/admin-config` | singleton-конфиг |
| GET | `/api/admin-config/services` | список услуг |
| POST | `/api/admin-config/services` | добавить услугу (`name`, `price_min`, `price_max`) |
| POST | `/api/admin-config/services/seed-demo` | 3 демо-услуги (Полировка / Химчистка / Керамика) |
| POST/GET | `/api/leads` | создать / список заявок |
| GET/PATCH/DELETE | `/api/leads/{id}` | одна заявка |
| PUT | `/api/lead-behaviors/{lead_id}` | сохранить/обновить метрики (upsert) |

## Запуск (на сервере с уже поднятой частью 1)

```bash
cd /root/OrderProcessing   # или путь к проекту
docker compose up -d --build backend nginx
docker ps
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/api/admin-config/services
```

Переменные БД — в `.env` (в git только `.env.example`):

```env
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=...
POSTGRES_PASSWORD=...
POSTGRES_DB=...
```

## Безопасность

- Секреты только в `.env` (не коммитится).
- Postgres без publish портов наружу.
- Backend без publish портов; снаружи — только Nginx.
- Данные заявок остаются на сервере внутри Docker-контура.

## Логи при отладке

```bash
docker logs -f order_backend
docker logs -f order_postgres
```
