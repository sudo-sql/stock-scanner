from sqlalchemy import CheckConstraint, UniqueConstraint

from database.models import ExecutedTrade, RealTimeSignal, SystemSetting, UserWatchlist


def test_system_settings_matches_verified_schema() -> None:
    table = SystemSetting.__table__
    assert table.c.id.type.python_type is int
    assert table.c.key.type.length == 50
    assert table.c.value.type.length == 255
    assert not table.c.key.nullable
    assert table.c.key.unique


def test_user_watchlists_matches_verified_schema() -> None:
    table = UserWatchlist.__table__
    assert table.c.ticker.type.length == 10
    assert table.c.company_name.type.length == 100
    assert table.c.company_name.nullable
    assert any(isinstance(constraint, UniqueConstraint) and {"user_id", "ticker"} == {col.name for col in constraint.columns} for constraint in table.constraints)
    assert list(table.c.user_id.foreign_keys)[0].target_fullname == "auth.users.id"


def test_real_time_signals_checks_match_database_values() -> None:
    table = RealTimeSignal.__table__
    assert table.c.signal_value.type.length == 15
    assert table.c.confidence_score.type.precision == 5
    assert table.c.confidence_score.type.scale == 2
    checks = " ".join(constraint.sqltext.text for constraint in table.constraints if isinstance(constraint, CheckConstraint))
    assert "STRONG BUY" in checks
    assert "EXECUTED" in checks


def test_executed_trades_matches_verified_schema() -> None:
    table = ExecutedTrade.__table__
    assert table.c.ticker.type.length == 10
    assert table.c.order_id_alpaca.type.length == 100
    assert table.c.quantity.type.precision == 12
    assert table.c.quantity.type.scale == 4
    assert table.c.execution_price.type.precision == 12
    assert table.c.execution_price.type.scale == 4
    assert any(isinstance(constraint, UniqueConstraint) and {"order_id_alpaca"} == {col.name for col in constraint.columns} for constraint in table.constraints)
