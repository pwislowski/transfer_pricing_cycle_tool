from typing import Optional

from transfer_pricing_cycle_tool.models import AdHocTemplateForm, Segment

from .base import BasePolicy


class Pi01(BasePolicy):
    def __init__(
        self, segment: Segment = Segment.L_DIS, tp_policy: Optional[str] = None
    ) -> None:
        super().__init__(segment=segment, tp_policy=tp_policy)
        self.condition_type = "PI01"

    def process_line_item(self, item: AdHocTemplateForm) -> dict:
        return self._build_upload_item(
            item=item,
            mark_up_fyi=0,
            mark_up_anomalies=0,
        ).model_dump()
