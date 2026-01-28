import pytest
from transfer_pricing_cycle_tool.models import (
    AdHocTemplateForm,
    CompanyCode,
    Segment,
    TradeRoute,
    TransferPricingPolicy,
)
from transfer_pricing_cycle_tool.policies.pi01 import Pi01
from transfer_pricing_cycle_tool.policies.zmic import Zmic
from transfer_pricing_cycle_tool.policies.zpr2 import Zpr2


def _build_model(
    standard_cost: float = 50.0,
    final_tp_price: float = 75.0,
    policy_name: str = "Resale Minus Bioscience",
) -> AdHocTemplateForm:
    trade_route = TradeRoute(
        from_=CompanyCode(company_code="AB01"),
        to=CompanyCode(company_code="CD01"),
    )
    return AdHocTemplateForm(
        trade_route=trade_route,
        sap_material="1234",
        uom="KG",
        segment=Segment.L_DIS,
        policy=TransferPricingPolicy.Resale_Minus_Bioscience,
        raw_policy_name=policy_name,
        standard_cost=standard_cost,
        currency="USD",
        final_tp_price=final_tp_price,
    )


def test_pi01_builds_expected_payload():
    model = _build_model()
    policy = Pi01(tp_policy="Resale Minus Bioscience")

    result = policy.process_line_item(model)

    assert result["Segment"] == "L-DIS"
    assert result["SellingCompany"] == "AB01"
    assert result["PurchasingCompany"] == "CD01"
    assert result["TPMaterial"] == "1234"
    assert result["TPPrice"] == 75.0
    assert result["TPBUoM"] == "KG"
    assert result["TPPolicy"] == "Resale Minus Bioscience"
    assert result["(%) If D minus or mark-up (FYI)"] == 0
    assert result["(%)If anomalies (PI02 or D)"] == 0
    assert result["Purchase/SellingTPprice"] == "Purchase TP Price"
    assert result["TPPricecurrency"] == "USD"


def test_zmic_calculates_markup_minus_one():
    model = _build_model(standard_cost=50.0, final_tp_price=75.0)
    policy = Zmic(tp_policy="Cost Plus HCDF")

    result = policy.process_line_item(model)

    expected_markup = (75.0 / 50.0 - 1) * 100
    assert result["(%) If D minus or mark-up (FYI)"] == pytest.approx(
        round(expected_markup, 2)
    )
    assert result["(%)If anomalies (PI02 or D)"] == pytest.approx(
        round(expected_markup, 2)
    )


def test_zpr2_calculates_markup_without_minus_one():
    model = _build_model(standard_cost=50.0, final_tp_price=75.0)
    policy = Zpr2(tp_policy="Mark Up Bioscience")

    result = policy.process_line_item(model)

    expected_markup = (75.0 / 50.0) * 100
    assert result["(%) If D minus or mark-up (FYI)"] == pytest.approx(
        round(expected_markup, 2)
    )
    assert result["(%)If anomalies (PI02 or D)"] == pytest.approx(
        round(expected_markup, 2)
    )
