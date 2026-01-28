from typing import Optional

from transfer_pricing_cycle_tool.models import AdHocTemplateForm, Segment

from .base import BasePolicy


class Zmic(BasePolicy):
    def __init__(
        self, segment: Segment = Segment.L_DIS, tp_policy: Optional[str] = None
    ) -> None:
        super().__init__(segment, tp_policy)
        self.condition_type = "ZMIC"

    def process_line_item(self, item: AdHocTemplateForm) -> dict:
        mark_up = 0
        if item.standard_cost:
            mark_up = (item.final_tp_price / item.standard_cost - 1) * 100
            if isinstance(mark_up, (float, int)):
                mark_up = round(mark_up, 2)

        return self._build_upload_item(
            item=item,
            mark_up_fyi=mark_up,
            mark_up_anomalies=mark_up,
        ).model_dump()
