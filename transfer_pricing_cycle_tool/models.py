from enum import StrEnum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)


class TransferPricingPolicy(StrEnum):
    Cost_Plus_CHI_APAC = "Cost Plus CHI APAC"
    Cost_Plus_HCDF = "Cost Plus HCDF"
    Mark_Up_Bioscience = "Mark Up Bioscience"
    Resale_Minus_Bioscience = "Resale Minus Bioscience"
    Resale_Minus_CHI_APAC = "Resale Minus CHI APAC"
    Resale_Minus_HCDF = "Resale Minus HCDF"
    Resale_Minus_Ingredients = "Resale Minus Ingredients"


class Segment(StrEnum):
    L_DIS = "L-DIS"
    L_CM = "L-CM"
    L_OM = "L-OM"
    L_THUB = "L-THUB"


class CompanyCode(BaseModel):
    company_code: Annotated[
        str,
        Field(frozen=True, pattern=r"^[a-zA-Z]{2}\d{2}$"),
        StringConstraints(min_length=1, max_length=4, to_upper=True),
    ]

    def __str__(self) -> str:
        return self.company_code


class TradeRoute(BaseModel):
    from_: CompanyCode
    to: CompanyCode

    def __str__(self):
        return f"{self.from_}>{self.to}"


class AdHocTemplateForm(BaseModel):
    trade_route: TradeRoute
    sap_material: Annotated[str, Field(frozen=True), StringConstraints(min_length=1)]
    uom: Annotated[
        str, Field(frozen=True), StringConstraints(min_length=1, max_length=5)
    ]
    purchase_tp_price: str = "Purchase TP Price"
    segment: Segment
    policy: TransferPricingPolicy
    raw_policy_name: str | None = None
    standard_cost: float
    currency: Annotated[
        str,
        Field(frozen=True),
        StringConstraints(min_length=1, max_length=3, pattern=r"[a-zA-Z]{3}"),
    ]
    final_tp_price: float


class SapProgrammeUploadItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    segment: Segment = Field(alias="Segment")
    selling_company: str = Field(alias="SellingCompany")
    purchasing_company: str = Field(alias="PurchasingCompany")
    tp_material: str = Field(alias="TPMaterial")
    tp_price: float = Field(alias="TPPrice")
    tp_buom: str = Field(alias="TPBUoM")
    per: int = Field(default=1, alias="Per")
    tp_policy: str | None = Field(default=None, alias="TPPolicy")
    mark_up_fyi: float = Field(alias="(%) If D minus or mark-up (FYI)")
    mark_up_anomalies: float = Field(alias="(%)If anomalies (PI02 or D)")
    purchase_selling_tp_price: str = Field(
        default="Purchase TP Price", alias="Purchase/SellingTPprice"
    )
    tp_price_currency: str = Field(alias="TPPricecurrency")
    period_from: str = Field(alias="PeriodFrom")
    period_to: str = Field(alias="PeriodTo")

    @field_validator("tp_price", "mark_up_fyi", "mark_up_anomalies")
    @classmethod
    def _non_negative(cls, value: float):
        if value < 0:
            raise ValueError("Price and markup values must be >= 0")
        return value

    def model_dump(self, **kwargs):
        kwargs.setdefault("by_alias", True)
        return super().model_dump(**kwargs)
