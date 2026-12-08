# Укратомприлад — корпоративний сайт

Django-сайт-візитівка (UA/EN) з адмінкою для співробітників.

## Версії (перевірено 2026-12-08)

| Компонент | Версія | Примітка |
|---|---|---|
| Python (образ) | 3.13 (`python:3.13-slim`) | django-ckeditor-5 офіційно підтримує до 3.13 |
| Django | 5.2.20 LTS | підтримка до 04.2028 |
| PostgreSQL | 18 (`postgres:18`) | 19 свіжа, обрано стабільнішу |
| psycopg | 3.3.10 | |
| gunicorn | 27.0.1 | |
| whitenoise | 6.12.0 | |

## Запуск локально

```bash
cp .env.example .env      # заповніть DJANGO_SECRET_KEY і POSTGRES_PASSWORD
docker compose up --build
```

- Сайт: http://localhost:8000/ (переадресує на `/uk/`), англійська — `/en/`
- Адмінка: http://localhost:8000/admin/
- Healthcheck: http://localhost:8000/healthz/ (`200 ok` або `503`, якщо БД недоступна)

Згенерувати секретний ключ:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

## Команди

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py test
docker compose exec web python manage.py makemessages -l en
```

Міграції також застосовуються автоматично під час старту контейнера
(вимкнути: `DJANGO_MIGRATE_ON_START=0`).

## Налаштування

- `config/settings/base.py` — спільні, `dev.py` — розробка (DEBUG, лист у консоль), `prod.py` — продакшн (типово в образі).
- Уся конфігурація — через змінні середовища, див. `.env.example`. Секрети в git не комітяться.

## Структура

```
config/          налаштування, urls, wsgi
apps/core/       головна, healthcheck
templates/       шаблони
static/          css, js, img, fonts
docker/          entrypoint.sh
```

Деплой і бекап БД/медіа будуть описані у фазі 7.
