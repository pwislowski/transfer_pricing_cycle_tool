from collections import defaultdict
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd
from pydantic import ValidationError

from transfer_pricing_cycle_tool.columns import (
    AdHocAttributes,
    PriceListAttributes,
)
from transfer_pricing_cycle_tool.config import PriceListConfig
from transfer_pricing_cycle_tool.logging import get_logger
from transfer_pricing_cycle_tool.models import (
    AdHocTemplateForm,
    CompanyCode,
    Segment,
    TradeRoute,
    TransferPricingPolicy,
)
from transfer_pricing_cycle_tool.policies import sap_programme_formatter_factory
from transfer_pricing_cycle_tool.processors.forex import ForexService
from transfer_pricing_cycle_tool.processors.zvaz5 import ZvazService


def _logger():
    return get_logger(__name__)


class TransferPriceList:
    def __init__(
        self,
        fname: Path | None,
        forex_service: ForexService,
        zvaz_service: ZvazService,
        config: PriceListConfig,
        df: pd.DataFrame | None = None,
    ) -> None:
        self.fname = fname
        self.config = config

        # initialize
        self.df_input = self._load_price_list(df)
        self.forex_service = forex_service
        self.zvaz_service = zvaz_service
        self.skipped_items = 0

    def _load_price_list(self, df: pd.DataFrame | None) -> pd.DataFrame:
        if df is None:
            if self.fname is None:
                raise ValueError("Either fname or df must be provided.")
            df = pd.read_excel(self.fname, sheet_name=self.config.sheet_name)

        if self.config.filter_on_exclude_col:
            df = df[df[self.config.filter_on_column] == self.config.filter_on_condition]  # type: ignore

        return df.reset_index(drop=True)  # type: ignore

    def _resolve_policy(
        self,
        policy_name: str,
        trade_route: TradeRoute,
        material_code: str | int,
    ) -> TransferPricingPolicy:
        if pd.isna(policy_name):
            _logger().warning(
                "missing_policy_name_defaulting_to_resale_minus_bioscience",
                trade_route=str(trade_route),
                material_code=str(material_code),
            )
            return TransferPricingPolicy.Resale_Minus_Bioscience

        try:
            return TransferPricingPolicy(policy_name)
        except ValueError:
            _logger().warning(
                "unknown_policy_defaulting_to_resale_minus_bioscience",
                trade_route=str(trade_route),
                material_code=str(material_code),
                policy_name=policy_name,
            )
            return TransferPricingPolicy.Resale_Minus_Bioscience

    def _get_configured_currency(self, sending_company: str) -> str | None:
        for default_currency in self.forex_service.config.default_currencies:
            if default_currency.company_code.upper() == sending_company.upper():
                currency = default_currency.ticker.upper()
                if not self.forex_service.currency_check(currency):
                    raise ValueError(
                        f"Configured currency {currency} for {sending_company} "
                        "is not available in forex data."
                    )
                _logger().info(
                    "using_configured_currency",
                    sending_company=sending_company,
                    currency=currency,
                )
                return currency

        return None

    def _parse_material_row(self, ser: pd.Series) -> AdHocTemplateForm:
        sending_company = ser[PriceListAttributes.SELLING_COMPANY]
        receiving_company = ser[PriceListAttributes.PURCHASING_COMPANY]
        mcode = ser[PriceListAttributes.TP_MATERIAL_FIXED]

        if TYPE_CHECKING:
            assert isinstance(sending_company, str)
            assert isinstance(receiving_company, str)

        tar_curr = self.zvaz_service.get_currency(
            sending_company, receiving_company, int(mcode)
        )
        if tar_curr is None:
            configured_currency = self._get_configured_currency(sending_company)
            if configured_currency is None:
                _logger().info(
                    "prompting_for_currency",
                    sending_company=sending_company,
                    receiving_company=receiving_company,
                    material_code=str(mcode),
                )
                tar_curr = self.forex_service.get_fallback_currency(sending_company)
            else:
                tar_curr = configured_currency

        tar_chf_fx = self.forex_service.get_projected_rate(tar_curr)

        std_chf = ser[PriceListAttributes.STANDARD_PRICE_GROUP_CURR]
        tp_chf = ser[PriceListAttributes.FINAL_PRICE]
        std_tar = std_chf / tar_chf_fx
        tp_tar = tp_chf / tar_chf_fx

        if tar_curr.lower() == "jpy":
            std_tar = round(std_tar)
            tp_tar = round(tp_tar)

        trade_route = TradeRoute(
            from_=CompanyCode(company_code=sending_company),
            to=CompanyCode(company_code=receiving_company),
        )
        policy_name = ser[PriceListAttributes.TP_POLICY]

        if TYPE_CHECKING:
            assert isinstance(policy_name, str)
            assert isinstance(mcode, str)

        policy = self._resolve_policy(policy_name, trade_route, mcode)
        segment = Segment(ser[PriceListAttributes.TP_SEGMENT_FINAL])
        uom = ser[PriceListAttributes.TP_BUOM]
        if TYPE_CHECKING:
            assert isinstance(uom, str)

        return AdHocTemplateForm(
            trade_route=trade_route,
            sap_material=str(mcode),
            uom=uom,
            segment=segment,
            policy=policy,
            raw_policy_name=policy_name,
            standard_cost=std_tar,
            currency=tar_curr,
            final_tp_price=tp_tar,
        )

    def _build_adhoc_models(self, xdf: pd.DataFrame) -> list[AdHocTemplateForm]:
        return [self._parse_material_row(ser) for _, ser in xdf.iterrows()]

    def build_adhoc_models(self) -> list[AdHocTemplateForm]:
        return self._build_adhoc_models(self.df_input)

    def _model_to_series(self, model: AdHocTemplateForm) -> pd.Series:
        return pd.Series(
            {
                AdHocAttributes.TRADE_ROUTE: str(model.trade_route),
                AdHocAttributes.SAP_MATERIAL: model.sap_material,
                AdHocAttributes.UOM: model.uom,
                AdHocAttributes.PURCHASE_TP_PRICE: model.purchase_tp_price,
                AdHocAttributes.SEGMENT: model.segment.value,
                AdHocAttributes.POLICY: model.raw_policy_name,
                AdHocAttributes.STD: model.standard_cost,
                AdHocAttributes.CURRENCY: model.currency,
                AdHocAttributes.FINAL_TP: model.final_tp_price,
            }
        )

    def transform_to_sap_upload_programe(self) -> pd.DataFrame:
        data = defaultdict(list)
        skipped = 0

        for model in self._build_adhoc_models(self.df_input):
            tp_policy_name = model.raw_policy_name
            policy_enum = model.policy
            if tp_policy_name is None:
                skipped += 1
                continue

            try:
                formatter = sap_programme_formatter_factory(policy_enum)
            except ValueError:
                _logger().warning(
                    "unknown_policy_skipping",
                    tp_policy=tp_policy_name,
                    sap_material=model.sap_material,
                    sending_company=model.trade_route.from_,
                    purchase_price=model.trade_route.to,
                )
                skipped += 1
                continue

            try:
                transformed = formatter.process_line_item(model)
            except ValidationError as exc:
                _logger().warning(
                    "invalid_upload_item_skipping",
                    tp_policy=tp_policy_name,
                    sap_material=model.sap_material,
                    trade_route=str(model.trade_route),
                    error=str(exc),
                )
                skipped += 1
                continue

            for k, i in transformed.items():
                data[k].append(i)

        self.skipped_items = skipped
        return pd.DataFrame(data)

    def build_sap_upload_dataframe(self) -> pd.DataFrame:
        return self.transform_to_sap_upload_programe()
