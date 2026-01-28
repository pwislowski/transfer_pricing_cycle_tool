from datetime import datetime
from typing import Optional

from transfer_pricing_cycle_tool.interfaces import SapProgrammeFormmater
from transfer_pricing_cycle_tool.models import (
    AdHocTemplateForm,
    SapProgrammeUploadItem,
    Segment,
)


class BasePolicy(SapProgrammeFormmater):
    def __init__(
        self, segment: Segment = Segment.L_DIS, tp_policy: Optional[str] = None
    ) -> None:
        self.segment = segment
        self.tp_policy = tp_policy

    def process_line_item(self, item: AdHocTemplateForm) -> dict: ...

    def _build_upload_item(
        self,
        item: AdHocTemplateForm,
        mark_up_fyi: float,
        mark_up_anomalies: float,
    ) -> SapProgrammeUploadItem:
        payload = {
            "Segment": item.segment,
            "SellingCompany": item.trade_route.from_.company_code,
            "PurchasingCompany": item.trade_route.to.company_code,
            "TPMaterial": item.sap_material,
            "TPPrice": item.final_tp_price,
            "TPBUoM": item.uom,
            "Per": 1,
            "TPPolicy": self.tp_policy,
            "(%) If D minus or mark-up (FYI)": mark_up_fyi,
            "(%)If anomalies (PI02 or D)": mark_up_anomalies,
            "Purchase/SellingTPprice": item.purchase_tp_price,
            "TPPricecurrency": item.currency,
            "PeriodFrom": self.get_current_period_formatted(),
            "PeriodTo": self.get_end_period_formatted(),
        }
        return SapProgrammeUploadItem.model_validate(payload)

    def get_current_period_formatted(self) -> str:
        today = datetime.now()
        month = f"0{today.month}" if today.month < 10 else str(today.month)
        return f"0{month}/{today.year}"

    def get_end_period_formatted(self) -> str:
        today = datetime.now()
        return f"012/{today.year}"
