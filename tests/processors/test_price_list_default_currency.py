import logging
from typing import Callable

import pandas as pd
import pytest

from transfer_pricing_cycle_tool.columns import PriceListAttributes
from transfer_pricing_cycle_tool.config import (
    DefaultCurrency,
    ForexConfig,
    PriceListConfig,
    ZvazConfig,
)
from transfer_pricing_cycle_tool.logging import configure_logging
from transfer_pricing_cycle_tool.processors.forex import ForexService
from transfer_pricing_cycle_tool.processors.price_list import TransferPriceList
from transfer_pricing_cycle_tool.processors.zvaz5 import ZvazService


def _make_forex_df() -> pd.DataFrame:
    return pd.DataFrame(
        [["USD", 1.0, 1.2], ["EUR", 0.9, 0.95]],
        columns=["ISO", "P Rate", "P Rate"],  # type:ignore
    )


def _make_price_list_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                PriceListAttributes.SELLING_COMPANY: "AB01",
                PriceListAttributes.PURCHASING_COMPANY: "CD01",
                PriceListAttributes.TP_MATERIAL_FIXED: 1234,
                PriceListAttributes.TP_BUOM: "KG",
                PriceListAttributes.TP_POLICY: "Resale Minus Bioscience",
                PriceListAttributes.TP_SEGMENT_FINAL: "L-DIS",
                PriceListAttributes.STANDARD_PRICE_GROUP_CURR: 60.0,
                PriceListAttributes.FINAL_PRICE: 120.0,
                PriceListAttributes.PURCHASE_SELLING_TP_PRICE: "Purchase TP Price",
            }
        ]
    )


def _make_zvaz_df_no_match() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Sending Company": "ZZ01",
                "Receiving Company": "YY01",
                "Material": 9999,
                "Currency": "EUR",
            }
        ]
    )


def _build_services(
    forex_config: ForexConfig,
    fallback_provider: Callable[[str], str] | None = None,
) -> tuple[ForexService, ZvazService]:
    def _raise_fallback(_: str) -> str:
        raise AssertionError("Fallback prompt should not be called.")

    if fallback_provider is None:
        fallback_provider = _raise_fallback

    forex_service = ForexService(
        None,
        forex_config,
        df=_make_forex_df(),
        fallback_provider=fallback_provider,
    )
    forex_service.config.default_currencies = forex_config.default_currencies
    zvaz_service = ZvazService(
        None,
        ZvazConfig(sheet_name="ignored"),
        df=_make_zvaz_df_no_match(),
        column_map={
            "sending": "Sending Company",
            "receiving": "Receiving Company",
            "material": "Material",
            "currency": "Currency",
        },
    )
    return forex_service, zvaz_service


def _build_price_list(
    forex_config: ForexConfig,
    fallback_provider: Callable[[str], str] | None = None,
) -> TransferPriceList:
    forex_service, zvaz_service = _build_services(
        forex_config, fallback_provider=fallback_provider
    )
    return TransferPriceList(
        None,
        forex_service=forex_service,
        zvaz_service=zvaz_service,
        config=PriceListConfig(
            sheet_name="ignored",
            filter_on_column="Exclude",
            filter_on_exclude_col=False,
            filter_on_condition=True,
        ),
        df=_make_price_list_df(),
    )


def test_default_currency_used_when_configured():
    forex_config = ForexConfig(sheet_name="ignored")
    forex_config.default_currencies = [
        DefaultCurrency(company_code="AB01", ticker="USD")
    ]
    tp_list = _build_price_list(forex_config)

    models = tp_list.build_adhoc_models()
    assert models[0].currency == "USD"


def test_invalid_configured_currency_raises():
    forex_config = ForexConfig(sheet_name="ignored")
    forex_config.default_currencies = [
        DefaultCurrency(company_code="AB01", ticker="ZZZ")
    ]

    tp_list = _build_price_list(forex_config)

    with pytest.raises(ValueError, match="Configured currency"):
        tp_list.build_adhoc_models()


def test_logs_when_using_configured_currency(capsys):
    configure_logging()
    logging.getLogger().setLevel(logging.INFO)

    forex_config = ForexConfig(sheet_name="ignored")
    forex_config.default_currencies = [
        DefaultCurrency(company_code="AB01", ticker="USD")
    ]
    tp_list = _build_price_list(forex_config)

    tp_list.build_adhoc_models()

    captured = capsys.readouterr()
    assert "using_configured_currency" in captured.out


def test_logs_when_prompting_for_currency(capsys):
    configure_logging()
    logging.getLogger().setLevel(logging.INFO)

    forex_config = ForexConfig(sheet_name="ignored")
    forex_config.default_currencies = []

    tp_list = _build_price_list(forex_config, fallback_provider=lambda _: "USD")

    tp_list.build_adhoc_models()

    captured = capsys.readouterr()
    assert "prompting_for_currency" in captured.out
