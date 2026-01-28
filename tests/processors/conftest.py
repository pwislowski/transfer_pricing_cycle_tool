import pandas as pd
import pytest
from transfer_pricing_cycle_tool.models import (
    AdHocTemplateForm,
    CompanyCode,
    Segment,
    TradeRoute,
    TransferPricingPolicy,
)
from transfer_pricing_cycle_tool.processors.communicator import ReferenceIndex


@pytest.fixture
def adhoc_model_factory():
    def _factory(
        sap_material: str = "100",
        selling_company: str = "AB01",
        purchasing_company: str = "CD01",
        currency: str = "USD",
        final_tp_price: float = 12.5,
    ) -> AdHocTemplateForm:
        trade_route = TradeRoute(
            from_=CompanyCode(company_code=selling_company),
            to=CompanyCode(company_code=purchasing_company),
        )
        return AdHocTemplateForm(
            trade_route=trade_route,
            sap_material=sap_material,
            uom="KG",
            segment=Segment.L_DIS,
            policy=TransferPricingPolicy.Resale_Minus_Bioscience,
            raw_policy_name="Resale Minus Bioscience",
            standard_cost=10.0,
            currency=currency,
            final_tp_price=final_tp_price,
        )

    return _factory


@pytest.fixture
def reference_index() -> ReferenceIndex:
    ref_df = pd.DataFrame(
        {
            "MaterialDesc": ["Widget A", "Widget B"],
            "MaterialOldSAP": ["OLD100", "OLD200"],
        },
        index=["100", "200"],  # type: ignore
    )
    bus_df = pd.DataFrame({"OrgBU": ["BU1", "BU2"]}, index=["100", "200"])  # type: ignore
    return ReferenceIndex.from_dataframes(ref_df, bus_df)


@pytest.fixture
def price_list_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "TPMaterial": ["100", "200", "200"],
            "OrgBU": ["BU1", "BU2", "BU2_DUP"],
        }
    )


@pytest.fixture
def ref_source_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "> Org: Bus.Un.": ["BU1", "BU2"],
            "Material": ["100", "200"],
            "Unnamed: 2": ["Widget A", "Widget B"],
            "> Mat: Old Mat.No": ["OLD100", "OLD200"],
        }
    )
