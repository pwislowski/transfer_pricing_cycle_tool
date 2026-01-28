import pandas as pd
import pytest

from transfer_pricing_cycle_tool.config import ZvazConfig
from transfer_pricing_cycle_tool.processors.zvaz5 import ZvazService


def test_zvaz_service_requires_df_or_fname():
    with pytest.raises(ValueError):
        ZvazService(fname=None, config=ZvazConfig())


def test_zvaz_service_get_currency_with_column_map():
    df = pd.DataFrame(
        {
            "Send": ["AB01"],
            "Recv": ["CD01"],
            "Mat": [123],
            "Curr": ["usd"],
        }
    )
    column_map = {
        "sending": "Send",
        "receiving": "Recv",
        "material": "Mat",
        "currency": "Curr",
    }

    service = ZvazService(fname=None, config=ZvazConfig(), df=df, column_map=column_map)

    assert service.get_currency("AB01", "CD01", 123) == "USD"
    assert service.get_currency("AB01", "CD01", 999) is None


def test_zvaz_service_get_currency_with_inferred_columns():
    df = pd.DataFrame(
        {
            "Sending Company": ["EF02"],
            "Receiving Company": ["GH03"],
            "Material Code": [456],
            "Currency": ["jpy"],
        }
    )

    service = ZvazService(fname=None, config=ZvazConfig(), df=df)

    assert service.get_currency("EF02", "GH03", 456) == "JPY"
    assert service.get_currency("EF02", "GH03", 999) is None
