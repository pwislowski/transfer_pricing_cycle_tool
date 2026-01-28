import pytest
from transfer_pricing_cycle_tool.models import (
    CompanyCode,
    SapProgrammeUploadItem,
    TradeRoute,
)


class TestCompanyCodeModel:
    def test_company_code_model(self, company_code_from: str):
        o = CompanyCode(company_code=company_code_from)
        assert o.company_code == company_code_from

    def test_company_code_model_invalid(self, company_code_bad: str):
        with pytest.raises(ValueError):
            CompanyCode(company_code=company_code_bad)

    def test_company_code_model_uppercase(self, company_code_lower_case: str):
        o = CompanyCode(company_code=company_code_lower_case)
        assert o.company_code == company_code_lower_case.upper()


class TestTradeRouteModel:
    def test_trade_route_model(self, company_code: CompanyCode):
        from_ = company_code
        to_ = company_code
        o = TradeRoute(from_=from_, to=to_)
        assert o.from_ == from_
        assert o.to == to_


class TestSapProgrammeUploadItem:
    def test_model_dump_uses_alias_keys(self):
        payload = {
            "Segment": "L-DIS",
            "SellingCompany": "AB01",
            "PurchasingCompany": "CD01",
            "TPMaterial": "1234",
            "TPPrice": 100.0,
            "TPBUoM": "KG",
            "Per": 1,
            "TPPolicy": "Resale Minus Bioscience",
            "(%) If D minus or mark-up (FYI)": 0.0,
            "(%)If anomalies (PI02 or D)": 0.0,
            "Purchase/SellingTPprice": "Purchase TP Price",
            "TPPricecurrency": "USD",
            "PeriodFrom": "01/2025",
            "PeriodTo": "12/2025",
        }
        item = SapProgrammeUploadItem.model_validate(payload)
        dumped = item.model_dump()
        assert dumped["Segment"] == "L-DIS"
        assert dumped["SellingCompany"] == "AB01"
        assert dumped["PurchasingCompany"] == "CD01"
        assert dumped["TPMaterial"] == "1234"
        assert dumped["TPPrice"] == 100.0
        assert dumped["TPBUoM"] == "KG"
        assert dumped["Per"] == 1
        assert dumped["TPPolicy"] == "Resale Minus Bioscience"
        assert dumped["(%) If D minus or mark-up (FYI)"] == 0.0
        assert dumped["(%)If anomalies (PI02 or D)"] == 0.0
        assert dumped["Purchase/SellingTPprice"] == "Purchase TP Price"
        assert dumped["TPPricecurrency"] == "USD"
        assert dumped["PeriodFrom"] == "01/2025"
        assert dumped["PeriodTo"] == "12/2025"

    def test_validation_rejects_negative_price(self):
        payload = {
            "Segment": "L-DIS",
            "SellingCompany": "AB01",
            "PurchasingCompany": "CD01",
            "TPMaterial": "1234",
            "TPPrice": -1.0,
            "TPBUoM": "KG",
            "Per": 1,
            "TPPolicy": "Resale Minus Bioscience",
            "(%) If D minus or mark-up (FYI)": 0.0,
            "(%)If anomalies (PI02 or D)": 0.0,
            "Purchase/SellingTPprice": "Purchase TP Price",
            "TPPricecurrency": "USD",
            "PeriodFrom": "01/2025",
            "PeriodTo": "12/2025",
        }
        with pytest.raises(ValueError):
            SapProgrammeUploadItem.model_validate(payload)

    def test_validation_rejects_negative_markup(self):
        payload = {
            "Segment": "L-DIS",
            "SellingCompany": "AB01",
            "PurchasingCompany": "CD01",
            "TPMaterial": "1234",
            "TPPrice": 100.0,
            "TPBUoM": "KG",
            "Per": 1,
            "TPPolicy": "Resale Minus Bioscience",
            "(%) If D minus or mark-up (FYI)": -0.01,
            "(%)If anomalies (PI02 or D)": 0.0,
            "Purchase/SellingTPprice": "Purchase TP Price",
            "TPPricecurrency": "USD",
            "PeriodFrom": "01/2025",
            "PeriodTo": "12/2025",
        }
        with pytest.raises(ValueError):
            SapProgrammeUploadItem.model_validate(payload)
