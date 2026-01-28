import pandas as pd
import pytest

from transfer_pricing_cycle_tool.config import ForexConfig
from transfer_pricing_cycle_tool.processors.forex import ForexService


def build_forex_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ["USD", 0.9, 0.95],
            ["EUR", 0.8, 0.85],
        ],
        columns=["ISO", "P Rate", "P Rate"],  # type:ignore
    )


def test_get_projected_rate_uses_second_p_rate_column():
    df = build_forex_df()
    service = ForexService(fname=None, config=ForexConfig(), df=df)

    assert service.get_projected_rate("usd") == 0.95


def test_currency_check():
    df = build_forex_df()
    service = ForexService(fname=None, config=ForexConfig(), df=df)

    assert service.currency_check("EUR") is True
    assert service.currency_check("jpy") is False


def test_fallback_provider_is_used_and_cached():
    df = build_forex_df()
    calls: list[str] = []

    def provider(entity: str) -> str:
        calls.append(entity)
        return "EUR"

    service = ForexService(
        fname=None, config=ForexConfig(), df=df, fallback_provider=provider
    )

    assert service.get_fallback_currency("AB01") == "EUR"
    assert service.get_fallback_currency("AB01") == "EUR"
    assert calls == ["AB01"]


def test_fallback_provider_invalid_currency_raises():
    df = build_forex_df()

    def provider(_: str) -> str:
        return "ZZZ"

    service = ForexService(
        fname=None, config=ForexConfig(), df=df, fallback_provider=provider
    )

    with pytest.raises(ValueError):
        service.get_fallback_currency("AB01")
