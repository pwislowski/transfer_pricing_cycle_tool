from abc import ABC, abstractmethod

from transfer_pricing_cycle_tool.models import AdHocTemplateForm


class SapProgrammeFormmater(ABC):
    @abstractmethod
    def process_line_item(self, item: AdHocTemplateForm) -> dict: ...
