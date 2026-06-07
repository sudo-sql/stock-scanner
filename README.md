# Real-Time Stock Scanner + Paper Trading Bot

FastAPI + Streamlit scaffold for a real-time, authenticated stock scanner with strict NASDAQ/NYSE-only screening and Alpaca paper execution.

## What It Does

- Uses Supabase Auth for user sessions.
- Stores authenticated user tickers in `public.user_watchlists`.
- Fetches point-in-time yfinance data on each scanner refresh.
- Rejects OTC, non-NASDAQ/NYSE, non-equity, out-of-range price, and low-volume tickers.
- Calculates RSI, MACD, EMAs, relative volume, and deterministic news sentiment without saving historical bars.
- Persists scanner decisions to `public.real_time_signals`.
- Routes manual and guarded automated paper orders to Alpaca, then records fills in `public.executed_trades`.

## Supabase Schema Verified

Project: `Stock Screener MVP` (`hirbytzdrpupuqgkyezh`)

The ORM maps these inspected tables:

- `system_settings`
- `user_watchlists`
- `real_time_signals`
- `executed_trades`

The legacy `public.watchlists` table is intentionally not used.

## Setup

1. Create `.env` from `.env.example`.
2. Fill in `SUPABASE_ANON_KEY`, `DATABASE_URL`, and optional Alpaca paper keys.
3. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

4. Apply the RLS policy script in Supabase SQL editor or with your preferred SQL runner:

```sql
-- database/policies/001_rls_policies.sql
```

5. Run the backend:

```powershell
uvicorn backend.main:app --reload
```

6. Run the frontend:

```powershell
streamlit run frontend/app.py
```

## Scanner Rules

- OTC/pink-sheet exchange codes are always rejected.
- Only yfinance exchange codes `NMS`, `NGM`, `NCM`, `NYQ`, and `NYS` are accepted.
- Price must be between `$1.00` and `$20.00`.
- Daily volume must be greater than `500,000`.
- Technical bars are fetched transiently and are not archived.

## Execution Safety

The global execution switch is stored in `system_settings` as `execution_mode`.

- `MANUAL`: scanner creates signals only; users can submit selected paper orders.
- `AUTOMATED`: only `STRONG BUY` signals with confidence at or above `AUTOMATED_MIN_CONFIDENCE` can submit a one-share Alpaca paper BUY.
- Missing Alpaca credentials disable execution and return a clear error instead of silently faking an order.

## API

- `GET /health`
- `GET /settings/execution-mode`
- `PUT /settings/execution-mode`
- `POST /scanner/run`
- `POST /signals/{signal_id}/execute`
- `GET /trades`

All routes except `/health` require a Supabase bearer token.

## Tests

```powershell
pytest
```

The test suite covers scanner filters, rating thresholds, ORM schema mapping, auth-required API behavior, scanner response contracts, Alpaca disabled state, and Streamlit style smoke checks.
