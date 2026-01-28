import pytest
from transfer_pricing_cycle_tool.models import CompanyCode


@pytest.fixture
def company_code_from():
    return "AB01"


@pytest.fixture
def company_code_to():
    return "CD01"


@pytest.fixture
def company_code_lower_case():
    return "aa01"


@pytest.fixture
def company_code_bad():
    return "aaa01"


@pytest.fixture
def company_code(company_code_from):
    return CompanyCode(company_code=company_code_from)
