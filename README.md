# Hotel Order Management

[![Tests](https://github.com/Chandan1771987/hotel-order-management/actions/workflows/tests.yml/badge.svg)](https://github.com/Chandan1771987/hotel-order-management/actions/workflows/tests.yml)

An open source Django app that helps small hotels and restaurants, in any country, take orders, track earnings, and plan how much of each dish to prepare tomorrow.

![The prep planner: how many of each dish to prepare on Christmas Day](docs/planner.jpg)

## Start it

You need [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/Chandan1771987/hotel-order-management.git
cd hotel-order-management
docker compose up -d --build
```

Open <http://localhost:8000>, pick your country, and the currency, time zone and language are filled in for you.

![The setup page with Japan chosen](docs/setup.jpg)

The page asks for a setup code, so that only the owner can finish the setup. It is in the log once you have opened the page:

```bash
docker compose logs app | grep "Setup code"
```

Orders, photos and accounts are kept in the `hotel-data` volume, and stay there when you update or restart. To fill a new install with a demo hotel instead:

```bash
docker compose exec -e DJANGO_DEBUG=1 app python manage.py seed_demo
```

## Features

- **Prep planner:** how many of each dish to prepare for each of the next 7 days, learned from your own sales, weekdays and public holidays.
- **Any country:** every current currency, with the right number of decimals, and every time zone. Tax can be added on top or already inside the price.
- **Five languages:** English, Spanish, French, Hindi and Arabic, which reads from right to left. Each person can switch.
- **Orders:** take in-person and online orders, and move them from received to preparing, ready and completed, or cancel them.
- **Menu:** items with prices, categories, photos and availability.
- **Customers, payments and deliveries:** a record of each for every order.
- **Admin dashboard:** today's sales, money collected and open orders.
- **Daily earnings:** sales, collected and outstanding per day for any dates, with CSV download.
- **Sales analytics:** sales by day, hour, category and order type.
- **Popular items:** best sellers, and which dishes are growing, slipping or not selling.
- **Staff:** approve new accounts, choose who is an admin, and deactivate accounts.

## How the prep planner works

For each dish the planner runs four simple methods side by side: the average for the weekday, a trend with weekday differences, the recent average, and the same day last week. It uses whichever has been closest lately for that dish, so a steady breakfast item and a weekend special can each get the method that suits them.

- **How many to prepare** comes from how far past predictions missed. "Waste less" aims to cover about half of the days, "Balanced" about 3 in 4, and "Avoid running out" about 9 in 10.
- **Public holidays** come from a calendar of your country. The planner learns how much busier or quieter they are for you, and moves carefully until it has seen several.
- **Days you are closed** are left out, so they never look like days with no sales.
- **New dishes** are listed as too new until they have 14 days of sales.

The page also shows how well the plan would have worked. It goes back over the last 28 open days and predicts each one using only the days before it, then compares that with simply making what sold on the same weekday last week.

![Planned and actual sales, with the plan's error next to the error from copying last week](docs/accuracy.jpg)

It runs in plain Python on the same server, and no sales data leaves it.

## Languages

![The planner in Arabic](docs/arabic.jpg)

The translations have not been checked by native speakers yet, so corrections are welcome. The texts are in `locale/`. After changing one, run `python manage.py compilemessages` (it needs GNU gettext).

## How the numbers work

- An order keeps the price and tax rate it was sold at, so changing the menu or the tax never changes past earnings.
- Sales include tax. Tax is rounded once per order, to the smallest unit of the currency.
- Sales count on the day the order was placed. Cancelled orders are left out.
- Collected means the order's payment is marked paid. Outstanding is everything else.
- Growing and slipping compare with the same number of days just before. An item needs at least 5 sales in one of the two periods and a change of 25% or more.

## Run it on Linux without Docker or internet

The app needs Python 3.10 or newer. It has no GPU code, and its pages load nothing from other sites.

```bash
./run.sh
```

This installs the packages into `.venv`, starts the app on <http://localhost:8000>, and keeps the data in `data/`. The setup code is printed in the same terminal. To let other devices on your network in, start it with `HOST=0.0.0.0` and add the computer's address to `ALLOWED_HOSTS`.

For a machine with no internet, first run this once on any computer that has it:

```bash
./get_packages.sh
```

It saves the packages in `vendor/wheels`, for Python 3.10 to 3.14 on Intel, AMD and ARM machines. Copy the whole project folder across, and `run.sh` installs from there without going online. They work on Linux systems with glibc 2.28 or newer, such as Debian 10, Ubuntu 20.04 and later. Alpine is not covered.

Password reset emails need a mail server the machine can reach. Without one, the reset link is printed in the terminal.

## Develop it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DJANGO_DEBUG=1
python manage.py migrate
python manage.py seed_demo      # optional demo data; prints the admin password
python manage.py runserver
```

Without the demo data, the site opens on the setup page, where you make the first admin account.

This uses a local SQLite file. To use MySQL 8.0, set `RDS_DB_NAME` and the other database settings below.

New accounts can't log in until an admin approves them. If you ever lose the last admin, make another from the command line:

```bash
python manage.py grant_admin user@example.com
```

## Configuration

Settings come from environment variables. `.env.example` lists them; Docker Compose reads them from a `.env` file; without Docker, set them yourself. Never commit real values.

| Variable | Used for |
| --- | --- |
| `DJANGO_DEBUG` | Set to `1` for local development only |
| `SECRET_KEY` | Signing sessions. Required in production, unless `DATA_DIR` is set |
| `DATA_DIR` | Folder for the SQLite file, menu photos and a secret key made on first start. Docker sets it to `/data` |
| `ALLOWED_HOSTS` | Domain names the site answers to, separated by commas. Required in production. Docker Compose uses `localhost` until you set it |
| `PORT` | The port Docker Compose opens (default `8000`) |
| `BEHIND_HTTPS_PROXY` | Set to `1` when a load balancer handles HTTPS and sets `X-Forwarded-Proto` |
| `RDS_DB_NAME`, `RDS_DB_USERNAME`, `RDS_DB_PASSWORD`, `RDS_HOSTNAME`, `RDS_PORT` | MySQL database |
| `DB_SOCKET` | MySQL socket path, instead of a hostname |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `AWS_BUCKET` | Keeping menu photos in S3 instead of on the server. Install `requirements-s3.txt` as well |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `MAIL_FROM` | Password reset emails. Without `SMTP_HOST` they are printed to the log |

To open the site to the internet, put it behind a web server or load balancer that handles HTTPS, set `ALLOWED_HOSTS` to your domain and `BEHIND_HTTPS_PROXY=1`. `Procfile` starts the app with gunicorn on hosts that use one.

Every approved account can see orders and customers, so only approve people you know.

## Tests

```bash
python manage.py test
```

GitHub runs them on SQLite and MySQL for every push, and also builds the Docker image, goes through the setup page, and checks the data survives a restart. Another check cuts the network on Linux, then installs, tests and runs the app.

## License

[MIT](LICENSE). The libraries in `static/` keep their own licenses, which are next to them: MIT for Semantic UI, Select2, Chart.js and jQuery, and the SIL Open Font License for the Lato font.
