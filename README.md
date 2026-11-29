# Order Processing — Часть 2

Закрытие домашнего задания по бэкенду, фронтенду, интеграции и логам.  
Ниже — те же **4 пункта**, что в задании, и подтверждение, что каждый выполнен. Далее — справочные разделы по API и запуску.

---

## 1. Подготовка и бэкенд — ✅ закрыто

**Требование:** контейнеры backend и БД запущены и видят друг друга; через Swagger создать ≥3 услуги с разными диапазонами цен; GET отдаёт список услуг.

**Как сделано:**

| Что | Реализация |
|-----|------------|
| Backend ↔ Postgres | Сервисы `order_backend` и `order_postgres` в Docker Compose, хост БД — `postgres` |
| Backend не снаружи | У backend нет `ports:` (только `expose: 8000`); снаружи — через Nginx |
| Модели / CRUD / роуты | `models/` (SQL в docstring + CRUD), `routes/`, сборка в `main.py` |
| 3 услуги с разными ценами | Полировка (5–25 тыс.), Химчистка (3–15 тыс.), Керамика (20–80 тыс.) |
| Создание через Swagger | `POST /api/admin-config/services` или `POST /api/admin-config/services/seed-demo` |
| GET списка услуг | `GET /api/admin-config/services` → JSON-массив услуг |

**Проверка:**

```bash
docker ps | grep -E "order_backend|order_postgres"
curl -s http://127.0.0.1:8080/api/admin-config/services
# или Swagger: http://<SERVER>:8080/docs
```

---

## 2. Фронтенд и сборка — ✅ закрыто

**Требование:** элитный стиль (белая тема, округлые шрифты, анимация); `npm run build`; CSS отдаётся без 404.

**Как сделано:**

| Что | Реализация |
|-----|------------|
| Белая тема | Светлый фон, белая панель формы, золотые акценты |
| Округлые шрифты | Google Fonts: **Nunito** + **Cormorant Garamond** |
| Анимация | Полупрозрачные золотые круги на canvas |
| Сборка | Vite: `npm run build` → `frontend/dist` |
| CSS без 404 | Статика из `frontend/dist` монтируется в Nginx; проверено `HOME:200`, `CSS:200` |

**Проверка:**

```bash
cd frontend && npm run build   # или: bash scripts/build-frontend.sh
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/
# в DevTools → Network: CSS/JS из /assets/ со статусом 200
```

Сайт: `http://<SERVER>:8080`

---

## 3. Интеграция и тестирование — ✅ закрыто

**Требование:** прокси API в Nginx (без 405/307); на главной выбрать услугу, заполнить форму, отправить; сообщение «Заявка отправлена!».

**Как сделано:**

| Что | Реализация |
|-----|------------|
| Прокси `/api` | Nginx `proxy_pass` → `backend:8000` (полный `$request_uri`) |
| Услуги в select | Фронт грузит `GET /api/admin-config`, строит выпадающий список |
| Бюджет по услуге | Ползунок берёт `price_min` / `price_max` выбранной услуги |
| Отправка | `POST /api/leads` + `PUT /api/lead-behaviors/{id}` (метрики) |
| Сообщение успеха | Текст на форме: **«Заявка отправлена!»** |

**Проверка (ручная):**

1. Открыть главную страницу.  
2. Выбрать услугу (например, «Керамика») — диапазон бюджета обновится.  
3. Заполнить контакты и отправить.  
4. Увидеть **«Заявка отправлена!»**.

---

## 4. Работа с логами — ✅ закрыто

**Требование:** при сбоях смотреть логи контейнеров (`Internal Server Error`, CORS, формат данных).

**Как сделано:** используется стандартный Docker logging; контейнер API — `order_backend`.

```bash
docker logs -f order_backend
docker logs --tail 100 order_backend
docker logs -f order_nginx
```

Типичные причины в логах: ошибка валидации тела запроса, недоступность Postgres, 502 если backend ещё не поднялся.

---

## Итог по ДЗ

| № | Пункт ДЗ | Статус |
|---|----------|--------|
| 1 | Подготовка и бэкенд | ✅ |
| 2 | Фронтенд и сборка | ✅ |
| 3 | Интеграция и тестирование | ✅ |
| 4 | Работа с логами | ✅ |

---

## Три таблицы

### 1. `leads` — заявка клиента
Одна строка = одна форма. PK: `id`.

| Поля (логически) | Содержание |
|------------------|------------|
| ФИО | `first_name`, `last_name`, `patronymic` |
| Контакты | `phone`, `email` |
| Бизнес | `business_niche`, `company_size`, `business_info`, `client_role` |
| Задача | `task_type`, `task_volume`, `need_volume`, `product_interest`, `result_deadline` |
| Бюджет и связь | `budget`, `contact_method`, `convenient_time`, `comment` |
| Служебное | `created_at` |

### 2. `lead_behaviors` — поведение на странице
Связь **1:1** с заявкой: PK/FK `lead_id` → `leads.id`.

| Поле | Смысл |
|------|--------|
| `time_on_page_seconds` | время на странице |
| `button_clicks` | JSON: клики |
| `cursor_hotspots` | JSON: зоны курсора |
| `return_count` | возвраты на страницу |
| `raw_metrics` | JSON: UA, viewport, timezone и т.п. |
| `updated_at` | обновление записи |

### 3. `admin_config` — настройки UI (singleton)
Всегда одна строка с `id = 1`.

| Поле | Смысл |
|------|--------|
| `services` | JSON-массив услуг `{id, name, price_min, price_max, …}` |
| `budget_min` / `budget_max` | общий fallback-диапазон бюджета |
| `updated_at` | время изменения |

Услуги живут **внутри** `services`; корневой `id: 1` — id конфига, не услуги.

---

## Структура (backend)

```
backend/
  core/
    db.py                 # драйвер PostgreSQL, init таблиц
  models/
    lead.py               # Lead + LeadCRUD (+ SQL в docstring)
    lead_behavior.py      # LeadBehavior + LeadBehaviorCRUD
    admin_config.py       # AdminConfig + AdminConfigCRUD
  routes/
    lead.py
    lead_behavior.py
    admin_config.py
  main.py                 # FastAPI app, подключение роутов
  Dockerfile
  requirements.txt
  .env.example
```

В каждом файле модели: класс сущности с SQL для `CREATE TABLE` в docstring и класс CRUD ниже.

---

## Основные эндпоинты

База снаружи: `http://<SERVER_IP>:8080` (через Nginx).

| Метод | Путь | Назначение |
|-------|------|------------|
| GET | `/health` | healthcheck |
| GET | `/docs` | Swagger UI |
| GET / PUT / DELETE | `/api/admin-config` | singleton-конфиг |
| GET | `/api/admin-config/services` | список услуг |
| POST | `/api/admin-config/services` | добавить услугу (`name`, `price_min`, `price_max`) |
| POST | `/api/admin-config/services/seed-demo` | 3 демо-услуги ДЗ |
| POST / GET | `/api/leads` | создать / список заявок |
| GET / PATCH / DELETE | `/api/leads/{id}` | одна заявка |
| PUT | `/api/lead-behaviors/{lead_id}` | сохранить метрики (upsert) |

---

## Запуск на сервере

Нужна уже развёрнутая инфраструктура части 1 (Compose, Postgres, Nginx).

```bash
cd /root/OrderProcessing    # путь к проекту на VPS

# переменные БД — в .env (шаблон: .env.example)
docker compose up -d --build backend nginx

docker ps
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/api/admin-config/services
```

Переменные окружения backend (из `.env` / compose):

```env
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=...
POSTGRES_PASSWORD=...
POSTGRES_DB=...
```

---

## Безопасность

- Секреты только в `.env` на сервере; в git — `.env.example` без реальных паролей.
- PostgreSQL **не** публикует порты наружу (только сеть `internal`).
- Backend **без** `ports:`; снаружи API только через Nginx (`/api`, `/health`, при необходимости `/docs`).
- Заявки и метрики хранятся и обрабатываются внутри контура сервера (Docker на той же машине).
