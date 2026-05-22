# Binance Futures Testnet Trading Bot

A production-style Python CLI trading bot for **Binance USDT-M Futures Testnet**. Clean modular architecture, Rich-powered terminal UI, structured logging, and full input validation.

---

## Project Structure

```
trading_bot/
├── cli.py              # CLI entrypoint (Typer + Rich)
├── client.py           # Binance REST API wrapper (httpx)
├── orders.py           # Order construction & execution
├── validators.py       # Input validation with clear errors
├── logging_config.py   # Rotating file + console logging
├── requirements.txt
├── .env.example
└── logs/
    └── trading.log     # Auto-created on first run
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Generate an API key from the dashboard

### 2. Install Dependencies

```bash
# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # macOS/Linux
# .venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env and fill in your testnet API key and secret
```

`.env`:
```dotenv
BINANCE_TESTNET_API_KEY=your_key_here
BINANCE_TESTNET_API_SECRET=your_secret_here
```

---

## Usage

### Option 1: Web Interface (New)
You can now run a sleek, modern web interface to place trades directly from your browser!
```bash
# Start the local server
uvicorn app:app --reload
```
Then, open your browser and navigate to: `http://127.0.0.1:8000`

### Option 2: Command Line Interface
```bash
python cli.py [OPTIONS]
```

### CLI Options

| Option | Short | Required | Description |
|---|---|---|---|
| `--symbol` | `-s` | ✓ | Trading pair, e.g. `BTCUSDT` |
| `--side` | `-d` | ✓ | `BUY` or `SELL` |
| `--type` | `-t` | ✓ | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | `-q` | ✓ | Order quantity |
| `--price` | `-p` | LIMIT / STOP_LIMIT | Limit price |
| `--stop-price` | `-sp` | STOP_LIMIT | Stop trigger price |
| `--dry-run` | | | Validate & print without sending |

---

## Sample Commands

### Market Order — Buy 0.001 BTC
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit Order — Sell 0.1 ETH at $3,200
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200
```

### Stop-Limit Order — Buy BTC with stop at $64,800, limit at $65,000
```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_LIMIT \
  --quantity 0.001 \
  --price 65000 \
  --stop-price 64800
```

### Dry Run (validate only, no order sent)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --dry-run
```

### Short flags
```bash
python cli.py -s BTCUSDT -d BUY -t LIMIT -q 0.002 -p 60000
```

---

## Sample Terminal Output

```
  ◈ Binance Futures Testnet  ◈

  ╭──────────────────────────────╮
  │       Order Request          │
  │  Symbol    BTCUSDT           │
  │  Side      BUY               │
  │  Type      LIMIT             │
  │  Quantity  0.001             │
  │  Price     60000             │
  ╰──────────────────────────────╯

  Connecting to Binance Futures Testnet…

  ╭──────────────────────────────╮
  │       Order Response         │
  │  Order ID    4611685366      │
  │  Symbol      BTCUSDT         │
  │  Side        BUY             │
  │  Type        LIMIT           │
  │  Status      NEW             │
  │  Executed    0               │
  ╰──────────────────────────────╯

  ✔  Order placed successfully!   ID: 4611685366
```

---

## Sample Log Output (`logs/trading.log`)

```
2024-10-14T09:31:02 | INFO     | orders | Placing BUY LIMIT order | symbol=BTCUSDT qty=0.001 price=60000
2024-10-14T09:31:02 | DEBUG    | client | → POST /fapi/v1/order | params: {symbol: BTCUSDT, ...}
2024-10-14T09:31:02 | DEBUG    | client | ← 200 | body: {"orderId":4611685366,"status":"NEW",...}
2024-10-14T09:31:02 | INFO     | orders | Order accepted | id=4611685366 status=NEW executedQty=0
2024-10-14T09:31:02 | INFO     | cli    | SUCCESS | orderId=4611685366 status=NEW
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API keys | Clear error with setup instructions |
| Invalid symbol/side/type | Validation error with hint |
| Price missing for LIMIT | Validation error |
| Binance API rejects order | HTTP status + Binance error message |
| Network timeout / unreachable | Friendly network error |
| Unexpected exception | Logged to file + user-facing message |

---

## Assumptions

- The bot assumes that the user has a Binance Futures Testnet account and has generated the required API keys.
- It assumes the API keys have the necessary permissions (trading enabled).
- It is assumed that the local system time is correctly synced to avoid timestamp errors with the Binance API.

---

## Architecture Notes

- **`client.py`** — All HTTP auth/signing/error handling in one place. Swap `httpx` for `requests` in <10 lines if needed.
- **`validators.py`** — Pure functions, no side effects. Easy to unit-test.
- **`orders.py`** — `OrderRequest` dataclass keeps params clean; `OrderResult` normalises the Binance response shape.
- **`logging_config.py`** — One `setup_logging()` call; all modules use `get_logger(__name__)`.
- **`cli.py`** — Typer handles arg parsing; Rich handles presentation. Business logic stays out.

---

## Running Tests

```bash
# Dry-run every order type to verify validation:
python cli.py -s BTCUSDT -d BUY  -t MARKET     -q 0.001 --dry-run
python cli.py -s ETHUSDT -d SELL -t LIMIT       -q 0.1 -p 3200 --dry-run
python cli.py -s BTCUSDT -d BUY  -t STOP_LIMIT  -q 0.001 -p 65000 --stop-price 64800 --dry-run

# Trigger validation errors:
python cli.py -s "" -d BUY -t MARKET -q 0.001          # empty symbol
python cli.py -s BTCUSDT -d BUY -t LIMIT -q 0.001      # missing price
python cli.py -s BTCUSDT -d BUY -t MARKET -q -5        # negative qty
```
