from __future__ import annotations

import os
from decimal import Decimal
from typing import Any

import pandas as pd
import streamlit as st

from frontend.services.api_client import BackendApiClient
from frontend.services.supabase_client import FrontendSession, FrontendSupabaseClient
from frontend.styles import DARK_WORKSTATION_CSS


st.set_page_config(page_title="Real-Time Stock Scanner", layout="wide")
st.markdown(DARK_WORKSTATION_CSS, unsafe_allow_html=True)


def main() -> None:
    _init_state()
    session = _session()
    _render_sidebar(session)
    _render_main(session)


def _init_state() -> None:
    st.session_state.setdefault("auth_session", None)
    st.session_state.setdefault("last_scan", None)
    st.session_state.setdefault("selected_signal_id", None)


def _supabase(session: FrontendSession | None = None) -> FrontendSupabaseClient:
    return FrontendSupabaseClient(
        supabase_url=os.getenv("SUPABASE_URL", "https://hirbytzdrpupuqgkyezh.supabase.co"),
        anon_key=os.getenv("SUPABASE_ANON_KEY", ""),
        access_token=session.access_token if session else None,
        refresh_token=session.refresh_token if session else None,
    )


def _api(session: FrontendSession) -> BackendApiClient:
    return BackendApiClient(os.getenv("BACKEND_URL", "http://localhost:8000"), session.access_token)


def _session() -> FrontendSession | None:
    data = st.session_state.get("auth_session")
    if not data:
        return None
    return FrontendSession(**data)


def _store_session(session: FrontendSession) -> None:
    st.session_state["auth_session"] = {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "user_id": session.user_id,
        "email": session.email,
    }


def _render_sidebar(session: FrontendSession | None) -> None:
    with st.sidebar:
        st.title("Stock Scanner")
        st.caption("NASDAQ/NYSE • $1-$20 • >500k volume • no OTC")
        if session is None:
            _render_auth_forms()
            return

        st.success(f"Signed in as {session.email or session.user_id}")
        if st.button("Sign out", use_container_width=True):
            st.session_state["auth_session"] = None
            st.session_state["last_scan"] = None
            st.rerun()

        st.divider()
        _render_watchlist_manager(session)


def _render_auth_forms() -> None:
    try:
        client = _supabase()
    except Exception as exc:
        st.error(str(exc))
        return

    sign_in_tab, sign_up_tab = st.tabs(["Sign in", "Sign up"])
    with sign_in_tab:
        email = st.text_input("Email", key="signin_email")
        password = st.text_input("Password", type="password", key="signin_password")
        if st.button("Sign in", use_container_width=True):
            try:
                _store_session(client.sign_in(email=email, password=password))
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    with sign_up_tab:
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_password")
        if st.button("Create account", use_container_width=True):
            try:
                session = client.sign_up(email=email, password=password)
                if session:
                    _store_session(session)
                    st.rerun()
                st.info("Account created. Check your email if confirmation is enabled in Supabase.")
            except Exception as exc:
                st.error(str(exc))

    st.divider()
    if st.button("Continue with Google", use_container_width=True):
        st.info("Google OAuth button is ready for provider setup in Supabase Auth.")
    if st.button("Continue with Facebook", use_container_width=True):
        st.info("Facebook OAuth button is ready for provider setup in Supabase Auth.")


def _render_watchlist_manager(session: FrontendSession) -> None:
    st.subheader("Watchlist")
    try:
        client = _supabase(session)
        rows = client.list_watchlist()
    except Exception as exc:
        st.error(str(exc))
        return

    with st.form("watchlist_form", clear_on_submit=True):
        ticker = st.text_input("Ticker", max_chars=10)
        company_name = st.text_input("Company name", max_chars=100)
        submitted = st.form_submit_button("Add / update", use_container_width=True)
    if submitted:
        try:
            client.add_watchlist_item(session.user_id, ticker, company_name)
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    if not rows:
        st.caption("Add tickers to run the scanner.")
        return

    for row in rows:
        left, right = st.columns([0.7, 0.3])
        left.write(f"**{row.get('ticker')}**")
        if right.button("Remove", key=f"remove_{row.get('id')}", use_container_width=True):
            try:
                client.delete_watchlist_item(int(row["id"]))
                st.rerun()
            except Exception as exc:
                st.error(str(exc))


def _render_main(session: FrontendSession | None) -> None:
    st.markdown(
        """
        <div class="scanner-header">
          <h1>Real-Time Stock Scanner</h1>
          <p>Point-in-time technical, sentiment, catalyst, liquidity, and execution controls.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if session is None:
        st.info("Sign in to manage your watchlist, refresh scanner signals, and submit Alpaca paper orders.")
        return

    api = _api(session)
    _render_execution_strip(api)

    controls, reasoning = st.columns([0.66, 0.34], gap="large")
    with controls:
        _render_scanner_controls(api)
        _render_signals_table()
    with reasoning:
        _render_reasoning_panel(api)

    st.divider()
    _render_trades_table(api)


def _render_execution_strip(api: BackendApiClient) -> None:
    mode_result = api.get_execution_mode()
    mode = mode_result.data.get("mode", "MANUAL") if mode_result.ok else "MANUAL"
    if not mode_result.ok:
        st.warning(mode_result.error)

    automated = st.toggle("Automated paper execution", value=mode == "AUTOMATED")
    desired_mode = "AUTOMATED" if automated else "MANUAL"
    if desired_mode != mode:
        update = api.set_execution_mode(desired_mode)
        if update.ok:
            mode = update.data["mode"]
            st.toast(f"Execution mode set to {mode}.")
        else:
            st.error(update.error)

    st.markdown(
        f"""
        <div class="metric-strip">
          <div class="metric-tile"><small>Execution Mode</small><strong>{mode}</strong></div>
          <div class="metric-tile"><small>Market Data</small><strong>yfinance live refresh</strong></div>
          <div class="metric-tile"><small>Universe</small><strong>NASDAQ/NYSE only</strong></div>
          <div class="metric-tile"><small>Paper Trading</small><strong>Alpaca gateway</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_scanner_controls(api: BackendApiClient) -> None:
    left, right = st.columns([0.7, 0.3])
    ad_hoc = left.text_input("Optional ad-hoc tickers", placeholder="Example: SOFI, PLTR, F")
    scan_clicked = right.button("Run scanner", type="primary", use_container_width=True)
    if scan_clicked:
        tickers = [item.strip().upper() for item in ad_hoc.split(",") if item.strip()] if ad_hoc else None
        result = api.run_scan(tickers=tickers)
        if result.ok:
            st.session_state["last_scan"] = result.data
            st.toast("Scanner refresh complete.")
        else:
            st.error(result.error)


def _render_signals_table() -> None:
    scan = st.session_state.get("last_scan")
    if not scan:
        st.caption("Run the scanner to populate real-time signals.")
        return

    signals = scan.get("signals", [])
    excluded = scan.get("excluded", [])
    if signals:
        df = pd.DataFrame(signals)
        display = df[
            [
                "id",
                "ticker",
                "current_price",
                "daily_volume",
                "signal_value",
                "confidence_score",
                "status",
                "automation_status",
            ]
        ].rename(
            columns={
                "id": "Signal ID",
                "ticker": "Ticker",
                "current_price": "Price",
                "daily_volume": "Volume",
                "signal_value": "Rating",
                "confidence_score": "Confidence",
                "status": "Status",
                "automation_status": "Automation",
            }
        )
        st.dataframe(display, use_container_width=True, hide_index=True)
    else:
        st.warning("No tickers passed the strict scanner filters during the latest refresh.")

    if excluded:
        with st.expander("Excluded tickers and filter reasons", expanded=False):
            for item in excluded:
                st.markdown(f"**{item['ticker']}**")
                for reason in item.get("reasons", []):
                    st.caption(reason)


def _render_reasoning_panel(api: BackendApiClient) -> None:
    scan = st.session_state.get("last_scan")
    signals = scan.get("signals", []) if scan else []
    st.markdown('<div class="reason-panel">', unsafe_allow_html=True)
    st.markdown("### Signal Reasoning")
    if not signals:
        st.caption("Select a signal after running the scanner.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    options = {f"{signal['ticker']} • {signal['signal_value']} • #{signal['id']}": signal for signal in signals}
    selected_label = st.selectbox("Signal", list(options.keys()))
    signal = options[selected_label]
    st.session_state["selected_signal_id"] = signal["id"]
    rating_class = _rating_class(signal["signal_value"])
    st.markdown(f"<p class='{rating_class}'>{signal['signal_value']} • {signal['confidence_score']}%</p>", unsafe_allow_html=True)
    for reason in signal.get("reasons", []):
        st.markdown(f"- {reason}")
    st.caption(signal.get("catalyst_summary", ""))

    st.divider()
    st.subheader("Manual paper order")
    side = st.selectbox("Side", ["BUY", "SELL"])
    quantity = st.number_input("Quantity", min_value=0.0001, value=1.0, step=1.0, format="%.4f")
    if st.button("Submit Alpaca paper order", use_container_width=True):
        result = api.execute_signal(signal_id=int(signal["id"]), side=side, quantity=float(quantity))
        if result.ok:
            st.success(f"Submitted order {result.data.get('order_id_alpaca') or ''}".strip())
        else:
            st.error(result.error)
    st.markdown("</div>", unsafe_allow_html=True)


def _render_trades_table(api: BackendApiClient) -> None:
    result = api.list_trades()
    st.subheader("Executed Trades")
    if not result.ok:
        st.warning(result.error)
        return
    trades = result.data or []
    if not trades:
        st.caption("No executed Alpaca paper trades have been recorded.")
        return
    df = pd.DataFrame(trades)
    st.dataframe(df, use_container_width=True, hide_index=True)


def _rating_class(rating: str) -> str:
    if "BUY" in rating:
        return "status-buy"
    if "SELL" in rating:
        return "status-sell"
    return "status-hold"


if __name__ == "__main__":
    main()
