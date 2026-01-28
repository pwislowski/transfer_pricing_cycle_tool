import pandas as pd
import pytest

from transfer_pricing_cycle_tool.processors.communicator import (
    Communicator,
    ReferenceIndex,
    write_comms,
)


def test_reference_index_from_dataframes_retains_values(
    reference_index: ReferenceIndex,
):
    assert reference_index.ref_df.loc["100", "MaterialDesc"] == "Widget A"
    assert reference_index.ref_df.loc["200", "MaterialOldSAP"] == "OLD200"
    assert reference_index.bus_df.loc["100", "OrgBU"] == "BU1"


def test_reference_index_from_sources_uses_read_excel(
    monkeypatch, ref_source_df: pd.DataFrame, price_list_df: pd.DataFrame
):
    def fake_read_excel(_fname: str) -> pd.DataFrame:
        return ref_source_df.copy()

    monkeypatch.setattr(pd, "read_excel", fake_read_excel)

    ref_index = ReferenceIndex.from_sources(
        ref_fnames=["ref1.xlsx", "ref2.xlsx"], otp_price_list=price_list_df
    )

    assert ref_index.ref_df.loc["100", "MaterialDesc"] == "Widget A"
    assert ref_index.ref_df.loc["200", "MaterialOldSAP"] == "OLD200"
    assert ref_index.bus_df.loc["100", "OrgBU"] == "BU1"
    assert ref_index.bus_df.loc["200", "OrgBU"] == "BU2"


def test_reference_index_from_sources_missing_reference_columns(monkeypatch):
    bad_ref_df = pd.DataFrame(
        {
            "Material": ["100"],
            "Unnamed: 2": ["Widget A"],
        }
    )

    def fake_read_excel(_fname: str) -> pd.DataFrame:
        return bad_ref_df.copy()

    monkeypatch.setattr(pd, "read_excel", fake_read_excel)

    with pytest.raises(ValueError):
        ReferenceIndex.from_sources(
            ref_fnames=["ref1.xlsx"], otp_price_list=pd.DataFrame()
        )


def test_reference_index_from_sources_missing_price_list_columns(
    monkeypatch, ref_source_df: pd.DataFrame
):
    def fake_read_excel(_fname: str) -> pd.DataFrame:
        return ref_source_df.copy()

    monkeypatch.setattr(pd, "read_excel", fake_read_excel)

    with pytest.raises(ValueError):
        ReferenceIndex.from_sources(
            ref_fnames=["ref1.xlsx"],
            otp_price_list=pd.DataFrame({"OrgBU": ["BU1"]}),
        )


def test_communicator_enriches_comms_df_from_models(
    reference_index: ReferenceIndex, adhoc_model_factory
):
    model = adhoc_model_factory(sap_material="100")

    comms = Communicator(
        [model],
        otp_price_list=pd.DataFrame(),
        reference_index=reference_index,
    )

    assert comms.comms_df.loc[0, "TPMaterial"] == "100"
    assert comms.comms_df.loc[0, "Material Description"] == "Widget A"
    assert comms.comms_df.loc[0, "Old SAP Code"] == "OLD100"
    assert comms.comms_df.loc[0, "Business Org"] == "BU1"
    assert comms.comms_df.loc[0, "SellingCompany"] == "AB01"
    assert comms.comms_df.loc[0, "PurchasingCompany"] == "CD01"


def test_write_comms_uses_reference_index_without_ref_files(
    monkeypatch, reference_index: ReferenceIndex, adhoc_model_factory
):
    model = adhoc_model_factory(sap_material="200")
    called = {"value": False}

    def fake_write(self) -> None:
        called["value"] = True

    monkeypatch.setattr(Communicator, "write_comms_files", fake_write)

    write_comms(
        [model],
        price_list_df=pd.DataFrame(),
        reference_index=reference_index,
    )

    assert called["value"] is True


def test_communicator_requires_reference_info(adhoc_model_factory):
    model = adhoc_model_factory()
    with pytest.raises(ValueError):
        Communicator([model], otp_price_list=pd.DataFrame())


def test_write_comms_requires_reference_info(adhoc_model_factory):
    model = adhoc_model_factory()
    with pytest.raises(ValueError):
        write_comms([model], price_list_df=pd.DataFrame())
