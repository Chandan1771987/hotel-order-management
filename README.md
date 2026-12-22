# Hotel Order Management

An open source Rails app that helps small hotels and restaurants take orders, track daily earnings, and see which dishes sell.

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

You need Ruby 2.7 and MySQL 5.7 or 8.0.

```bash
bundle install
rails db:create db:schema:load
rails db:seed      # optional demo data; prints the admin password
rails server
```

Development connects to MySQL as `root` with no password through `/tmp/mysql.sock`. Set `DB_SOCKET` to use another socket.

New accounts can't log in until an admin approves them. For the first admin, sign up on the site and then run:

```bash
rails "admin:grant[user@example.com]"
```

## Configuration

Settings come from environment variables. `.env.example` lists them; the app does not load `.env` files by itself. Never commit real values.

| Variable | Used for |
| --- | --- |
| `SECRET_KEY_BASE` | Signing sessions in production |
| `APP_TIME_ZONE` | Where a day starts and ends (default `Asia/Kolkata`) |
| `RDS_DB_NAME`, `RDS_DB_USERNAME`, `RDS_DB_PASSWORD`, `RDS_HOSTNAME`, `RDS_PORT` | Production database |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `AWS_BUCKET` | Menu photos in production |

Every approved account can see orders and customers, so only approve people you know.

## Tests

```bash
rails test
```

## License

[MIT](LICENSE)
