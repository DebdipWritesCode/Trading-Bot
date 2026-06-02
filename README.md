# Binance Futures Testnet Trading Bot

Small Python CLI application for placing MARKET, LIMIT, and STOP_LIMIT orders on Binance USDT-M Futures Testnet.

Base URL used by default:

```text
https://testnet.binancefuture.com
```

## Project Structure

```text
trading_bot/
  bot/
    client.py          # signed Binance REST client
    orders.py          # order request model and Binance params
    validators.py      # CLI input validation
    logging_config.py  # log file setup
  cli.py               # argparse CLI entry point
tests/                 # standard-library unittest tests
logs/                  # generated example logs
```

## Setup

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create Binance Futures Testnet API credentials, copy the example env file, and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```text
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_BASE_URL=https://testnet.binancefuture.com
```

You can also export `BINANCE_API_KEY` and `BINANCE_API_SECRET` directly in your shell. Shell env vars take precedence over `.env` values.

## Run Orders

MARKET order:

```bash
python3 -m trading_bot \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001 \
  --log-file logs/market_order.log
```

LIMIT order:

```bash
python3 -m trading_bot \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 90000 \
  --log-file logs/limit_order.log
```

STOP_LIMIT order:

```bash
python3 -m trading_bot \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_LIMIT \
  --quantity 0.002 \
  --price 63000 \
  --stop-price 64000 \
  --log-file logs/stop_limit_order.log
```

Interactive prompt mode:

```bash
python3 -m trading_bot --interactive
```

Dry run without sending an API request:

```bash
python3 -m trading_bot \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001 \
  --dry-run \
  --log-file logs/market_order.log
```

By default, the CLI attempts to load credentials from `.env`. To use another file, pass `--env-file path/to/file`.

The CLI prints:

- order request summary
- order response details: `orderId`, `status`, `executedQty`, `avgPrice`
- success or failure message

## Logging

Real orders log signed API request metadata, response bodies, and errors to the selected `--log-file`.
The `signature` field is redacted in logs.

Included log files:

- `logs/market_order.log`
- `logs/limit_order.log`

These included files contain live Binance Futures Testnet request/response logs. API signatures are redacted.

## Validation And Error Handling

The CLI validates:

- symbol format, including USDT suffix
- side: `BUY` or `SELL`
- order type: `MARKET`, `LIMIT`, or `STOP_LIMIT`
- positive decimal quantity
- positive price for LIMIT and STOP_LIMIT orders
- no price for MARKET orders
- positive stop-price for STOP_LIMIT orders

Binance API errors and network failures are logged and reported as clear CLI failures.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Assumptions

- This bot targets Binance USDT-M Futures Testnet only.
- LIMIT and STOP_LIMIT orders use `timeInForce=GTC`. STOP_LIMIT is sent to Binance Futures as API type `STOP` with `stopPrice`.
- Exchange-specific filters such as min notional, step size, tick size, leverage, and margin mode are left to Binance API validation.
- Credentials are read from `BINANCE_API_KEY` and `BINANCE_API_SECRET`, optionally loaded from `.env` via `python-dotenv`.
