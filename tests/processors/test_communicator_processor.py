import pandas as pd

from transfer_pricing_cycle_tool.processors.communicator import (
    Communicator,
    ReferenceIndex,
)


def _build_communicator_stub() -> Communicator:
    comm = Communicator.__new__(Communicator)
    comm.sap_upload_df = pd.DataFrame({"TPMaterial": ["100", "200", "300"]})
    ref_df = pd.DataFrame(
        {
            "MaterialDesc": ["Mat A", "Mat B"],
            "MaterialOldSAP": ["OLD100", "OLD200"],
        },
        index=["100", "200"],  # type:ignore
    )
    bus_df = pd.DataFrame({"OrgBU": ["BU1", "BU3"]}, index=["100", "300"])  # type:ignore
    comm.reference_index = ReferenceIndex.from_dataframes(ref_df, bus_df)
    return comm


class TestCommunicatorLoadBusDf:
    def test_load_bus_df_deduplicates_and_indexes(self):
        df = pd.DataFrame(
            {
                "TPMaterial": ["100", "100", "200"],
                "OrgBU": ["BU1", "BU1_DUP", "BU2"],
                "Other": ["X", "Y", "Z"],
            }
        )

        bus_df = ReferenceIndex._load_bus_df(df)

        assert list(bus_df.index) == ["100", "200"]
        assert bus_df.loc["100", "OrgBU"] == "BU1"
        assert bus_df.loc["200", "OrgBU"] == "BU2"


class TestCommunicatorAppendColumns:
    def test_append_material_desc(self):
        comm = _build_communicator_stub()
        xdf = comm.sap_upload_df.copy()

        out = comm._append_material_desc(xdf)

        assert "Material Description" in out.columns
        assert out["Material Description"].tolist()[0] == "Mat A"
        assert out["Material Description"].tolist()[1] == "Mat B"
        assert pd.isna(out["Material Description"].tolist()[2])

    def test_append_old_material_code(self):
        comm = _build_communicator_stub()
        xdf = comm.sap_upload_df.copy()

        out = comm._append_old_material_code(xdf)

        assert "Old SAP Code" in out.columns
        assert out["Old SAP Code"].tolist()[0] == "OLD100"
        assert out["Old SAP Code"].tolist()[1] == "OLD200"
        assert pd.isna(out["Old SAP Code"].tolist()[2])

    def test_append_business_org(self):
        comm = _build_communicator_stub()
        xdf = comm.sap_upload_df.copy()

        out = comm._append_business_org(xdf)

        assert "Business Org" in out.columns
        assert out["Business Org"].tolist()[0] == "BU1"
        assert out["Business Org"].tolist()[1] == ""
        assert out["Business Org"].tolist()[2] == "BU3"
