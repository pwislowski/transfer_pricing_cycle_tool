from typing import Dict, Self

from pydantic import BaseModel, ConfigDict, Field

from transfer_pricing_cycle_tool.interfaces import SapProgrammeFormmater
from transfer_pricing_cycle_tool.models import TransferPricingPolicy

from .pi01 import Pi01
from .zmic import Zmic
from .zpr2 import Zpr2


class PolicySpec(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    policy: TransferPricingPolicy
    formatter: SapProgrammeFormmater


class PolicyRegistry(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    items: Dict[TransferPricingPolicy, PolicySpec] = Field(default_factory=dict)

    def get_formatter(
        self, policy: TransferPricingPolicy
    ) -> SapProgrammeFormmater | None:
        spec = self.items.get(policy)
        if spec is None:
            return None
        return spec.formatter

    @classmethod
    def build_default(cls) -> Self:
        policies = [
            PolicySpec(
                policy=TransferPricingPolicy.Cost_Plus_CHI_APAC,
                formatter=Pi01(tp_policy="Cost Plus CHI APAC"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Cost_Plus_HCDF,
                formatter=Zmic(tp_policy="Cost Plus HCDF"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Mark_Up_Bioscience,
                formatter=Zpr2(tp_policy="Mark Up Bioscience"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Resale_Minus_Bioscience,
                formatter=Pi01(tp_policy="Resale Minus Bioscience"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Resale_Minus_CHI_APAC,
                formatter=Pi01(tp_policy="Resale Minus CHI APAC"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Resale_Minus_HCDF,
                formatter=Zmic(tp_policy="Resale Minus HCDF"),
            ),
            PolicySpec(
                policy=TransferPricingPolicy.Resale_Minus_Ingredients,
                formatter=Pi01(tp_policy="Resale Minus Ingredients"),
            ),
        ]
        return cls(items={policy.policy: policy for policy in policies})


POLICY_REGISTRY = PolicyRegistry.build_default()


def sap_programme_formatter_factory(
    policy: TransferPricingPolicy,
) -> SapProgrammeFormmater:
    formatter = POLICY_REGISTRY.get_formatter(policy)
    if formatter is None:
        raise ValueError(f"Unknown policy: {policy}")
    return formatter
