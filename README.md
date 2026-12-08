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
| django-modeltranslation | 0.20.6 | поля UA/EN, EN → fallback на UA |
| django-ckeditor-5 | 0.2.20 | rich text в адмінці |
| Pillow | 13.0.0 | зображення |
| nh3 | 0.3.8 | очищення HTML з rich text (захист від XSS) |
| django-tasks | 0.12.0 | бекпорт `django.tasks` з Django 6.0 (фонові задачі) |
| django-tasks-db | 0.13.0 | черга задач у PostgreSQL + `db_worker` |
| GSAP + ScrollTrigger | 3.12.7 | анімації (локально в `static/vendor/`, стандартна безкоштовна ліцензія GSAP) |
| Lenis | 1.1.20 | плавний скрол (MIT, `static/vendor/`) |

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

## Сервіси

| Сервіс | Що робить |
|---|---|
| `db` | PostgreSQL 18 |
| `web` | gunicorn (Django), застосовує міграції під час старту |
| `worker` | `manage.py db_worker`: виконує фонові задачі (листи з контактної форми) |

Контактна форма зберігає звернення й ставить лист у чергу; відвідувач не чекає SMTP.
Якщо пошта недоступна, задача отримує статус FAILED (адмінка → Django Tasks DB), звернення лишається в адмінці.

```bash
docker compose logs -f worker                                        # логи відправки листів
docker compose exec worker python manage.py check_task_queue         # чи обробляється черга
docker compose exec worker python manage.py prune_db_task_results --help   # очищення старих записів задач
```

## Зображення

Під час завантаження фото повертається за EXIF-орієнтацією, EXIF (зокрема GPS) видаляється, розмір обмежується 2560px.
Поруч з оригіналом створюються WebP-мініатюри (`*.w480.webp`, `*.w960.webp`, `*.w1600.webp`; логотипи — 200/400).
SVG-логотипи перевіряються на скрипти й зовнішні посилання; сертифікати — лише справжні PDF.

```bash
docker compose exec web python manage.py rebuild_images   # перегенерувати мініатюри (після деплою/зміни розмірів)
```

## SEO

- `DJANGO_SITE_URL` — публічна адреса сайту (`https://…`) для canonical, Open Graph і sitemap; порожня → береться з запиту.
- `DJANGO_SEO_INDEX=1` — **лише на продакшені**. Інакше `robots.txt` віддає `Disallow: /`, а сторінки мають `noindex`.
- `/sitemap.xml` (обидві мови, hreflang), `/robots.txt`; JSON-LD: `Organization` (головна), `BreadcrumbList`, `NewsArticle`.
- Картинка для соцмереж за замовчуванням: `static/img/og-default.png` (1200×630).
- Favicon: `static/img/favicon.ico` (16/32/48 px, емблема з `logo.png` на navy-фоні; також віддається за адресою `/favicon.ico`). Перегенерувати разом з `og-default.png`, коли буде SVG-логотип.

## Безпека

- Rich text з адмінки очищується від небезпечного HTML (`nh3`, білий список тегів панелі CKEditor) при збереженні та при виводі (фільтр `|rich`).
- Вхід в адмінку: після `ADMIN_LOGIN_LIMIT` (5) невдалих спроб з одного IP або для одного логіна вхід блокується на `ADMIN_LOGIN_WINDOW` (900 с). Розблокувати раніше: `docker compose exec web python manage.py shell -c "from django.core.cache import cache; cache.clear()"`.
- Сесія адмінки триває `DJANGO_SESSION_AGE` (8 год), а не 2 тижні, як типово в Django.
- Контактна форма: honeypot, мітка часу, ліміт `CONTACT_RATE_LIMIT` (5) прийнятих і `CONTACT_INVALID_LIMIT` (30) відхилених відправок з одного IP за `CONTACT_RATE_WINDOW` (600 с). Для IPv6 усі ліміти рахуються за мережею /64.
- Завантаження зображень у текст CKEditor вимкнено (`/ckeditor5/image_upload/` завжди повертає 403): фото додаються лише через поля моделей з перевіркою вмісту.
- Заголовки `Content-Security-Policy` і `Permissions-Policy` ставить `apps.core.middleware.SecurityHeadersMiddleware` (`CSP_PUBLIC` / `CSP_ADMIN` у `base.py`). Публічні сторінки: лише власні файли, без inline-скриптів і стилів — не додавайте в шаблони `style="…"` чи `<script>` без `src`. Файли з `/media/` отримують `CSP_MEDIA` (`default-src 'none'; style-src 'unsafe-inline'; sandbox`); на продакшені медіа віддає nginx і ставить той самий заголовок. nginx не повинен дублювати CSP для інших відповідей Django.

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

- Щоб локально бачити завантажені фото в адмінці, у `.env` поставте `DJANGO_SERVE_MEDIA=1` (на продакшені медіа віддає nginx).
- `config/settings/base.py` — спільні, `dev.py` — розробка (DEBUG, лист у консоль), `prod.py` — продакшн (типово в образі).
- Уся конфігурація — через змінні середовища, див. `.env.example`. Секрети в git не комітяться.

## Структура

```
config/          налаштування, urls, wsgi
apps/core/       налаштування сайту (SiteSettings, факти), головна, healthcheck, спільні утиліти
apps/projects/   категорії, проєкти, фото проєктів
apps/partners/   партнери, сертифікати
apps/team/       команда
apps/news/       новини
apps/vacancies/  вакансії
apps/contact/    звернення з форми
templates/       шаблони
static/          css, js, img, fonts
docker/          entrypoint.sh
```

Деплой і бекап БД/медіа будуть описані у фазі 7.
