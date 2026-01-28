from typing import Callable

import pandas as pd
import pytest
from transfer_pricing_cycle_tool.columns import PriceListAttributes
from transfer_pricing_cycle_tool.config import (
    ForexConfig,
    PriceListConfig,
    ZvazConfig,
)
from transfer_pricing_cycle_tool.models import (
    AdHocTemplateForm,
    TransferPricingPolicy,
)
from transfer_pricing_cycle_tool.processors.forex import ForexService
from transfer_pricing_cycle_tool.processors.price_list import TransferPriceList
from transfer_pricing_cycle_tool.processors.zvaz5 import ZvazService


def _make_forex_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ["USD", 1.0, 1.2],
            ["JPY", 100.0, 110.0],
        ],
        columns=["ISO", "P Rate", "P Rate"],  # type:ignore
    )


def _make_price_list_df(
    selling_company: str = "AB01",
    purchasing_company: str = "CD01",
    material_code: int = 1234,
    uom: str = "KG",
    policy: str = "Resale Minus Bioscience",
    segment: str = "L-DIS",
    std_chf: float = 60.0,
    final_chf: float = 120.0,
    exclude: bool = False,
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                PriceListAttributes.SELLING_COMPANY: selling_company,
                PriceListAttributes.PURCHASING_COMPANY: purchasing_company,
                PriceListAttributes.TP_MATERIAL_FIXED: material_code,
                PriceListAttributes.TP_BUOM: uom,
                PriceListAttributes.TP_POLICY: policy,
                PriceListAttributes.TP_SEGMENT_FINAL: segment,
                PriceListAttributes.STANDARD_PRICE_GROUP_CURR: std_chf,
                PriceListAttributes.FINAL_PRICE: final_chf,
                PriceListAttributes.PURCHASE_SELLING_TP_PRICE: "Purchase TP Price",
                PriceListAttributes.EXCLUDE: exclude,
            }
        ]
    )


def _make_zvaz_df(
    sending: str,
    receiving: str,
    material: int,
    currency: str,
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Sending Company": sending,
                "Receiving Company": receiving,
                "Material": material,
                "Currency": currency,
            }
        ]
    )


def _build_services(
    forex_df: pd.DataFrame,
    zvaz_df: pd.DataFrame,
    zvaz_column_map: dict[str, str],
    fallback_provider: Callable[[str], str] | None = None,
) -> tuple[ForexService, ZvazService]:
    forex_service = ForexService(
        None,
        ForexConfig(sheet_name="ignored"),
        df=forex_df,
        fallback_provider=fallback_provider,
    )
    zvaz_service = ZvazService(
        None,
        ZvazConfig(sheet_name="ignored"),
        df=zvaz_df,
        column_map=zvaz_column_map,
    )

    return forex_service, zvaz_service


def _build_price_list(
    price_list_df: pd.DataFrame,
    forex_service: ForexService,
    zvaz_service: ZvazService,
) -> TransferPriceList:
    config = PriceListConfig(
        sheet_name="ignored",
        filter_on_column=PriceListAttributes.EXCLUDE,
        filter_on_exclude_col=True,
    )

    return TransferPriceList(
        None,
        forex_service=forex_service,
        zvaz_service=zvaz_service,
        config=config,
        df=price_list_df,
    )


def test_builds_adhoc_model_from_row():
    price_df = _make_price_list_df()
    zvaz_df = _make_zvaz_df("AB01", "CD01", 1234, "USD")
    forex_df = _make_forex_df()
    column_map = {
        "sending": "Sending Company",
        "receiving": "Receiving Company",
        "material": "Material",
        "currency": "Currency",
    }

    forex_service, zvaz_service = _build_services(forex_df, zvaz_df, column_map)
    processor = _build_price_list(price_df, forex_service, zvaz_service)

    models = processor._build_adhoc_models(price_df)
    assert len(models) == 1
    model = models[0]
    assert isinstance(model, AdHocTemplateForm)
    assert model.trade_route.from_.company_code == "AB01"
    assert model.trade_route.to.company_code == "CD01"
    assert model.currency == "USD"
    assert model.sap_material == "1234"
    assert model.policy == TransferPricingPolicy.Resale_Minus_Bioscience
    assert model.standard_cost == pytest.approx(60.0 / 1.2)
    assert model.final_tp_price == pytest.approx(120.0 / 1.2)


def test_fallback_currency_used_when_zvaz_missing():
    price_df = _make_price_list_df()
    zvaz_df = pd.DataFrame(
        [
            {
                "Sending Company": "XX01",
                "Receiving Company": "YY01",
                "Material": 9999,
                "Currency": "EUR",
            }
        ]
    )
    forex_df = _make_forex_df()
    column_map = {
        "sending": "Sending Company",
        "receiving": "Receiving Company",
        "material": "Material",
        "currency": "Currency",
    }

    forex_service, zvaz_service = _build_services(
        forex_df, zvaz_df, column_map, fallback_provider=lambda _: "USD"
    )
    processor = _build_price_list(price_df, forex_service, zvaz_service)

    models = processor._build_adhoc_models(price_df)
    assert models[0].currency == "USD"
    assert forex_service.get_fallback_currency("AB01") == "USD"


def test_transform_to_sap_upload_programme_respects_policy_mapping():
    price_df = _make_price_list_df(policy="Resale Minus Bioscience")
    zvaz_df = _make_zvaz_df("AB01", "CD01", 1234, "USD")
    forex_df = _make_forex_df()
    column_map = {
        "sending": "Sending Company",
        "receiving": "Receiving Company",
        "material": "Material",
        "currency": "Currency",
    }

    forex_service, zvaz_service = _build_services(forex_df, zvaz_df, column_map)
    processor = _build_price_list(price_df, forex_service, zvaz_service)

    sap_df = processor.transform_to_sap_upload_programe()
    assert len(sap_df) == 1
    row = sap_df.iloc[0]
    assert row["SellingCompany"] == "AB01"
    assert row["PurchasingCompany"] == "CD01"
    assert row["TPMaterial"] == "1234"
    assert row["TPPricecurrency"] == "USD"
    assert row["TPPolicy"] == "Resale Minus Bioscience"
    assert row["Segment"] == "L-DIS"
    assert row["TPPrice"] == pytest.approx(120.0 / 1.2)


def test_jpy_values_are_rounded():
    price_df = _make_price_list_df(
        std_chf=1000.0,
        final_chf=2000.0,
    )
    zvaz_df = _make_zvaz_df("AB01", "CD01", 1234, "JPY")
    forex_df = _make_forex_df()
    column_map = {
        "sending": "Sending Company",
        "receiving": "Receiving Company",
        "material": "Material",
        "currency": "Currency",
    }

    forex_service, zvaz_service = _build_services(forex_df, zvaz_df, column_map)
    processor = _build_price_list(price_df, forex_service, zvaz_service)

    models = processor._build_adhoc_models(price_df)
    assert models[0].currency == "JPY"
    assert models[0].standard_cost == 9
    assert models[0].final_tp_price == 18
