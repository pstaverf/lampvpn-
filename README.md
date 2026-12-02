# LampVPN

Telegram VPN shop: aiogram-бот + Telegram Mini App + FastAPI, подписки выдаются через панель Marzban.
Оплата — Telegram Stars, CryptoPay (USDT) и внутренний баланс (реферальные начисления).

## Состав

| Компонент | Путь | Что делает |
| --- | --- | --- |
| `api` | `api/` | FastAPI: авторизация по `initData`, `/api/*`, вебхук CryptoPay `/wh/cb`, фоновые задачи по истечении подписок |
| `bot` | `bot/` | aiogram 3: `/start`, меню, подписка и ссылка для Happ, рефералка, оплата Stars (`successful_payment`) |
| `core` | `core/` | конфиг (`cfg`), БД и модели (`db`, `md`), бизнес-логика (`sv`), клиенты Marzban (`mz`) и CryptoPay (`pa/cp`), Redis (`rd`), Telegram (`nt`) |
| `migrations` | `migrations/` | Alembic: `0001` схема, `0002` триал, `0003` промокод в платеже |
| `webapp` | `webapp/` | Telegram Mini App (React + Vite), запросы идут на `/api`, сборка с `base: /app/` |
| `deploy` | `deploy/` | базовый `xray_config.json` для Marzban и пример конфигурации nginx |

Схема: Mini App и бот ходят в один и тот же FastAPI, API и бот работают с Postgres, Redis и Marzban.
Бот использует long polling, отдельный вебхук для него не нужен.

Всё публикуется на одном домене, без поддоменов:

| Путь | Что отдаётся |
| --- | --- |
| `/app/` | статика Mini App |
| `/api/` | FastAPI |
| `/wh/cb` | вебхук CryptoPay |
| `/sub/<token>` | подписка Marzban |

## Требования

- Docker 24+ и Docker Compose v2 на сервере (Linux).
- Один домен: на нём `/app` (Mini App), `/api`, `/wh/cb` и `/sub` (подписки Marzban).
- HTTPS: Telegram открывает Mini App только по https, Marzban отдаёт ссылки только по https.
- Токен бота от [@BotFather](https://t.me/BotFather), бот создан как Mini App (`WEBAPP_URL`).
- Токен CryptoPay (если нужны платежи в USDT) и включённые Stars у бота (по умолчанию доступны).

## Конфигурация

```bash
cp .env.example .env
```

Обязательно заполнить:

| Переменная | Значение |
| --- | --- |
| `BOT_TOKEN` | токен бота |
| `BOT_USERNAME` | username бота без `@` |
| `ADMINS` | Telegram ID администраторов через запятую |
| `DOMAIN` | домен, на котором всё лежит |
| `WEBAPP_URL` | адрес Mini App: `https://<домен>/app` (он же меню-кнопка бота) |
| `WEBAPP_ORIGIN` | origin для CORS: `https://<домен>` без пути |
| `DB_PASS` | пароль Postgres (генерируется один раз, попадает и в Postgres, и в API) |
| `REDIS_PASS` | пароль Redis |
| `MZ_PASS` | пароль суперпользователя Marzban (`MZ_USER`) |
| `MZ_SUB_HOST`, `MZ_SUB_PATH` | домен и путь подписок (`lampvpn.example`, `/sub` → `https://<домен>/sub/<token>`) |
| `CP_TOKEN` | токен CryptoPay, если используются платежи USDT |
| `PRICE_CUR`, `REF_PCT` | валюта цен и процент реферальных начислений |
| `JOB_EVERY`, `JOB_WARN` | период фоновых задач (сек) и за сколько дней предупреждать об истечении |

Пример генерации паролей:

```bash
openssl rand -hex 24   # DB_PASS
openssl rand -hex 24   # REDIS_PASS
openssl rand -hex 24   # MZ_PASS
```

`API_SECRET` зарезервирован под будущую подпись внутренних вызовов и сейчас кодом не используется.
`MZ_PORT` — порт inbound'а Xray на хосте; он должен совпадать с портом inbound'а, который вы создадите в панели Marzban.

## Запуск

```bash
mkdir -p deploy/marzban
docker compose up -d --build
docker compose ps
docker compose logs -f api bot
```

Что происходит при старте:

1. Поднимаются `postgres`, `redis`, `marzban`.
2. `api` ждёт готовности Postgres и Redis, выполняет `alembic upgrade head` и запускает `uvicorn` на `API_PORT` (по умолчанию 8080, наружу публикуется только на `127.0.0.1`).
3. `bot` ждёт, пока миграции дойдут до head, и запускает `python -m bot.main`.
4. Фоновый цикл внутри `api` каждые `JOB_EVERY` секунд помечает истёкшие подписки, выключает их в Marzban и присылает предупреждения за `JOB_WARN` дней.

Проверка:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/api/me   # 401 без initData — норма
docker compose logs --tail=50 marzban
```

## Миграции

Миграции применяются автоматически при старте `api`. Вручную:

```bash
docker compose run --rm api alembic upgrade head
docker compose run --rm api alembic current
docker compose run --rm api alembic downgrade -1
```

Новая миграция после правки моделей в `core/md.py`:

```bash
docker compose run --rm api alembic revision --autogenerate -m "change"
```

## Первичное наполнение

Тариф «Пробный доступ» создаётся миграцией `0002`. Платные тарифы, промокоды и остальное добавляются SQL-ом
(цены и лимиты — свои):

```bash
docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" <<'SQL'
insert into plan (nm, days, gb, dev, pr, pr_usdt, pr_star, act, tr) values
  ('1 месяц',   30,  0, 3, 199, 2.50, 150, true, false),
  ('3 месяца',  90,  0, 3, 499, 6.00, 350, true, false),
  ('12 месяцев', 365, 0, 5, 1490, 18.00, 1000, true, false);

insert into promo (cd, pct, lim) values ('LAMP10', 10, 100);
SQL
```

`gb = 0` — без лимита трафика, `dev` — число устройств (показывается в интерфейсе), `pr` — цена в `PRICE_CUR`,
`pr_usdt` — цена в USDT, `pr_star` — цена в звёздах.

## Marzban

Marzban поднимается в том же compose, данные — в `deploy/marzban` (`db.sqlite3`, `xray_config.json`).
Панель доступна только с хоста: `127.0.0.1:8000`.

1. Открыть панель через SSH-туннель: `ssh -L 8000:127.0.0.1:8000 user@server`, затем `http://127.0.0.1:8000/dashboard/`.
2. Логин `MZ_USER` / `MZ_PASS`.
3. Создать inbound (`VLESS` + `REALITY` или `VLESS` + TLS) на порту `443` и том же протоколе, что в `MZ_PROXIES`.
4. Порт inbound'а должен совпадать с `MZ_PORT` из `.env` — compose публикует `${MZ_PORT}:443/tcp`. Если nginx уже занял 443, либо освободите порт, либо настройте SNI-роутинг в `stream`-блоке nginx.
5. Ссылки на подписку приложение берёт из Marzban (`subscription_url`) и подставляет `https://MZ_SUB_HOST`, поэтому `XRAY_SUBSCRIPTION_URL_PREFIX` в compose указывает на основной домен, а `XRAY_SUBSCRIPTION_PATH` — на `sub`.

Клиент API создаёт пользователя с именем `u<id>` и выдаёт его в Happ по ссылке `https://<домен>/sub/<token>`,
которую nginx проксирует в Marzban.

## Mini App

Сборка и размещение статики на хосте:

Mini App собирается с `base: "/app/"` (`webapp/vite.config.ts`), поэтому ассеты грузятся с `/app/assets/...`.

```bash
cd webapp
npm ci
npm run build      # результат в webapp/dist
sudo mkdir -p /var/www/app
sudo cp -r dist/. /var/www/app/
```

Nginx-конфигурация — `deploy/nginx.conf.example`: один сервер на одном домене отдаёт `/app/` из `/var/www/app`
и проксирует `/api/` и `/wh/cb` на `127.0.0.1:8080`, а `/sub/` — на Marzban (`127.0.0.1:8000`).
Если в `.env` изменён `API_PORT`, поправьте `upstream` в конфиге.
Сертификаты — Let's Encrypt (`certbot --nginx`).

```bash
sudo cp deploy/nginx.conf.example /etc/nginx/conf.d/lampvpn.conf
sudo nginx -t && sudo systemctl reload nginx
```

После этого в BotFather: `/setmenubutton` (или Bot Settings → Menu Button) → `https://<домен>/app`.
`WEBAPP_URL` в `.env` должен совпадать с этим адресом.

## Платежи

**Telegram Stars.** Работает без настройки: бот выставляет счёт в `XTR`, `successful_payment` проводит платёж и продлевает подписку.

**CryptoPay.** В приложении CryptoPay укажите вебхук:

```
https://<домен>/wh/cb
```

Подпись проверяется по `CP_TOKEN` (`Crypto-Pay-API-Signature`), без неё запрос отбивается 403.
После оплаты вебхук проводит платёж по `invoice_id` или по `payload` вида `p<id>`.

**Баланс.** Начисления рефереров копятся в `usr.bal` и списываются при покупке с `prov = "bal"`.

## Обновление и эксплуатация

```bash
git pull
docker compose up -d --build      # миграции применит api при старте
docker compose logs -f api bot
docker compose restart bot
```

Бэкап:

```bash
docker compose exec -T postgres pg_dump -U "$DB_USER" "$DB_NAME" | gzip > backup-$(date +%F).sql.gz
docker compose stop marzban && tar czf marzban-$(date +%F).tar.gz deploy/marzban && docker compose start marzban
```

Логи и диагностика:

```bash
docker compose logs --tail=200 api
docker compose logs --tail=200 marzban
docker compose exec redis redis-cli -a "$REDIS_PASS" ping
```

Частые проблемы:

| Симптом | Причина |
| --- | --- |
| `502 vpn` в API и боте | Marzban недоступен или `MZ_USER`/`MZ_PASS` неверны |
| «Тарифы временно недоступны» | не заполнена таблица `plan` (см. «Первичное наполнение») |
| Mini App не открывается | нет https на `WEBAPP_URL` или адрес не совпадает с меню-кнопкой бота |
| Пустая страница в `/app/` | статика собрана со старым `base` — пересоберите `webapp` (`npm run build`) |
| 404 на `/sub/<token>` | nginx не проксирует `/sub/` или `MZ_SUB_PATH` не совпадает с путём в панели Marzban |
| Пустая ссылка на подписку | inbound в Marzban не создан либо Xray не запустился (см. `docker compose logs marzban`) |
| Вебхук CryptoPay 403 | неверный `CP_TOKEN` (подпись считается от него) |
