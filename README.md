# Hotel Order Management

An open source Django app that helps small hotels and restaurants take orders, track daily earnings, and see which dishes sell.

## Features

- **Orders:** take in-person and online orders, and move them from received to preparing, ready and completed, or cancel them.
- **Menu:** items with prices, categories, photos and availability.
- **Customers, payments and deliveries:** a record of each for every order.
- **Admin dashboard:** today's sales, money collected and open orders.
- **Daily earnings:** sales, collected and outstanding per day for any dates, with CSV download.
- **Sales analytics:** sales by day, hour, category and order type.
- **Popular items:** best sellers, and which dishes are growing, slipping or not selling.
- **Staff:** approve new accounts, choose who is an admin, and deactivate accounts.

## How the numbers work

- An order keeps the price it was sold at, so changing the menu never changes past earnings.
- Sales count on the day the order was placed. Cancelled orders are left out.
- Collected means the order's payment is marked paid. Outstanding is everything else.
- Growing and slipping compare with the same number of days just before. An item needs at least 5 sales in one of the two periods and a change of 25% or more.

## Setup

You need Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DJANGO_DEBUG=1
python manage.py migrate
python manage.py seed_demo      # optional demo data; prints the admin password
python manage.py runserver
```

This uses a local SQLite file. To use MySQL 8.0, set `RDS_DB_NAME` and the other database settings below.

New accounts can't log in until an admin approves them. For the first admin, sign up on the site and then run:

```bash
python manage.py grant_admin user@example.com
```

## Moving from the Rails version

The app was first written in Rails and uses the same database tables, so existing orders, customers, logins and menu photos carry over.

1. Back up the database.
2. On the last Rails version (commit `87453eb`), run `rails db:migrate`.
3. Point the settings below at that database and run `python manage.py migrate --fake-initial`.

Photos stored on disk must stay in the `storage` folder. Photos on S3 are read from the same bucket. Everyone has to log in again once.

## Configuration

Settings come from environment variables. `.env.example` lists them; the app does not load `.env` files by itself. Never commit real values.

| Variable | Used for |
| --- | --- |
| `DJANGO_DEBUG` | Set to `1` for local development only |
| `SECRET_KEY_BASE` | Signing sessions. Required in production |
| `ALLOWED_HOSTS` | Domain names the site answers to, separated by commas. Required in production |
| `BEHIND_HTTPS_PROXY` | Set to `1` when a load balancer handles HTTPS and sets `X-Forwarded-Proto` |
| `APP_TIME_ZONE` | Where a day starts and ends (default `Asia/Kolkata`) |
| `RDS_DB_NAME`, `RDS_DB_USERNAME`, `RDS_DB_PASSWORD`, `RDS_HOSTNAME`, `RDS_PORT` | MySQL database |
| `DB_SOCKET` | MySQL socket path, instead of a hostname |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `AWS_BUCKET` | Menu photos in production |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `MAIL_FROM` | Password reset emails. Without `SMTP_HOST` they are printed to the log |

`Procfile` starts the app with gunicorn in production.

Every approved account can see orders and customers, so only approve people you know.

## Tests

```bash
python manage.py test
```

## License

[MIT](LICENSE)
