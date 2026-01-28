from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from transfer_pricing_cycle_tool.models import AdHocTemplateForm

from .price_list import TransferPriceList


class ReferenceIndex:
    """Holds reference data for material lookups."""

    def __init__(self, ref_df: pd.DataFrame, bus_df: pd.DataFrame) -> None:
        self.ref_df = ref_df
        self.bus_df = bus_df

    @classmethod
    def from_sources(
        cls, ref_fnames: list[str], otp_price_list: pd.DataFrame
    ) -> "ReferenceIndex":
        ref_df = cls._load_ref_df(ref_fnames)
        bus_df = cls._load_bus_df(otp_price_list)
        return cls(ref_df, bus_df)

    @classmethod
    def from_dataframes(
        cls, ref_df: pd.DataFrame, bus_df: pd.DataFrame
    ) -> "ReferenceIndex":
        return cls(ref_df.copy(), bus_df.copy())

    @classmethod
    def _load_bus_df(cls, xdf: pd.DataFrame) -> pd.DataFrame:
        """Loads Price List as a reference table."""
        scope = ["TPMaterial", "OrgBU"]
        missing = [col for col in scope if col not in xdf.columns]
        if missing:
            raise ValueError(
                f"Missing required price list columns: {', '.join(missing)}"
            )
        xdf = xdf[scope]  # type: ignore
        xdf = xdf.drop_duplicates(subset=["TPMaterial"])  # type: ignore
        xdf["TPMaterial"] = xdf["TPMaterial"].astype(str)  # type:ignore
        xdf = xdf.set_index("TPMaterial")

        return xdf

    @classmethod
    def _load_ref_df(cls, fnames: list[str]) -> pd.DataFrame:
        xdf = pd.DataFrame()
        cols_map = {
            "> Org: Bus.Un.": "BU",
            "Material": "Material",
            "Unnamed: 2": "MaterialDesc",
            "> Mat: Old Mat.No": "MaterialOldSAP",
        }

        for i, fname in enumerate(fnames):
            tdf = pd.read_excel(fname)

            missing = [col for col in cols_map.keys() if col not in tdf.columns]
            if missing:
                raise ValueError(
                    f"Missing required reference columns in {fname}: "
                    f"{', '.join(missing)}"
                )

            tdf = tdf[list(cols_map.keys())]
            if TYPE_CHECKING:
                assert isinstance(tdf, pd.DataFrame)

            tdf.columns = [cols_map[c] for c in tdf.columns]

            if i == 0:
                xdf = tdf.copy(deep=True)
            else:
                xdf = pd.concat([xdf, tdf], axis=0)

        xdf = xdf.drop_duplicates(subset=["Material"])
        if TYPE_CHECKING:
            assert xdf is pd.DataFrame

        xdf["Material"] = xdf["Material"]  # type: ignore
        xdf = xdf.set_index("Material")  # type: ignore

        return xdf


class Communicator:
    """Enriches SAP upload output with reference data and writes comms files."""

    def __init__(
        self,
        adhoc_models: list[AdHocTemplateForm],
        otp_price_list: pd.DataFrame,
        ref_fnames: list[str] | None = None,
        reference_index: ReferenceIndex | None = None,
    ) -> None:
        if reference_index is None:
            if ref_fnames is None:
                raise ValueError(
                    "ref_fnames is required when reference_index is not provided."
                )
            reference_index = ReferenceIndex.from_sources(ref_fnames, otp_price_list)

        self.reference_index = reference_index
        self.sap_upload_df = self._build_sap_upload_df(adhoc_models)
        self.comms_df = self._build_comms_df(self.sap_upload_df)

    def _build_sap_upload_df(
        self, adhoc_models: list[AdHocTemplateForm]
    ) -> pd.DataFrame:
        rows: list[dict[str, object]] = []
        for model in adhoc_models:
            rows.append(
                {
                    "TPMaterial": model.sap_material,
                    "SellingCompany": model.trade_route.from_.company_code,
                    "PurchasingCompany": model.trade_route.to.company_code,
                    "TPBUoM": model.uom,
                    "TPPolicy": model.raw_policy_name,
                    "TPPrice": model.final_tp_price,
                    "TPPricecurrency": model.currency,
                    "Segment": model.segment.value,
                    "Purchase/SellingTPprice": model.purchase_tp_price,
                }
            )

        return self._normalize_sap_upload_df(pd.DataFrame(rows))

    def _normalize_sap_upload_df(self, xdf: pd.DataFrame) -> pd.DataFrame:
        xdf = xdf.copy()
        xdf["TPMaterial"] = xdf["TPMaterial"].astype(int).astype(str)  # type: ignore
        return xdf

    def _build_comms_df(self, xdf: pd.DataFrame) -> pd.DataFrame:
        return (
            xdf.pipe(self._append_material_desc)
            .pipe(self._append_old_material_code)
            .pipe(self._append_business_org)
        )

    def _create_output_dir(self) -> Path:
        output_dir = Path.cwd() / "output" / "comms"
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def write_comms_files(self) -> None:
        output_dir = self._create_output_dir()
        fname = str(output_dir / "{bu} - {entity} {market_side}.xlsx")

        # ensure no duplicates for CHI subdivisions
        business_orgs = set(
            [
                "CHI" if "CHI" in x else x
                for x in self.comms_df["Business Org"].unique()  # type:ignore
            ]
        )

        for bu in business_orgs:
            data_snippet = self.comms_df[
                self.comms_df["Business Org"].str.contains(bu)  # type:ignore
            ]

            for vendor in data_snippet["SellingCompany"].unique():  # type:ignore
                vendor_dataset = data_snippet[data_snippet["SellingCompany"] == vendor]  # type:ignore
                tfname = fname.format(
                    bu=bu,
                    entity=vendor,
                    market_side="Vendor",
                )

                if TYPE_CHECKING:
                    assert isinstance(vendor_dataset, pd.DataFrame)

                vendor_dataset.to_excel(tfname, index=False)

            for buyer in data_snippet["PurchasingCompany"].unique():  # type:ignore
                bdf = data_snippet[data_snippet["PurchasingCompany"] == buyer]  # type:ignore
                tfname = fname.format(
                    bu=bu,
                    entity=buyer,
                    market_side="Market",
                )
                if TYPE_CHECKING:
                    assert isinstance(bdf, pd.DataFrame)

                bdf.to_excel(tfname, index=False)

        return

    def _append_old_material_code(self, xdf: pd.DataFrame) -> pd.DataFrame:
        materials = xdf["TPMaterial"]
        xdf["Old SAP Code"] = materials.map(
            self.reference_index.ref_df["MaterialOldSAP"]  # type: ignore
        )

        return xdf

    def _append_material_desc(self, xdf: pd.DataFrame) -> pd.DataFrame:
        materials = xdf["TPMaterial"]
        xdf["Material Description"] = materials.map(
            self.reference_index.ref_df["MaterialDesc"]  # type: ignore
        )

        return xdf

    def _append_business_org(self, xdf: pd.DataFrame) -> pd.DataFrame:
        materials = xdf["TPMaterial"]
        xdf["Business Org"] = materials.map(
            self.reference_index.bus_df["OrgBU"]  # type: ignore
        ).fillna("")

        return xdf


def increment_period_from(v: str) -> str:
    [mnt, ye] = v.split("/")
    mnt = int(mnt) + 1
    mnt = f"0{mnt}" if mnt < 10 else str(mnt)

    return f"0{mnt}/{ye}"


def write_sap_upload(tp_list: TransferPriceList) -> Path:
    sap_upload_df = tp_list.transform_to_sap_upload_programe()
    sap_upload_df["PeriodFrom"] = sap_upload_df["PeriodFrom"].map(increment_period_from)  # type:ignore

    output_dir = Path.cwd() / "output" / "sap_upload"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "sap_upload.xlsx"
    sap_upload_df.to_excel(output_path, index=False)

    return output_path


def write_comms(
    adhoc_models: list[AdHocTemplateForm],
    price_list_df: pd.DataFrame,
    ref_fnames: list[str] | None = None,
    reference_index: ReferenceIndex | None = None,
) -> None:
    if reference_index is None:
        if ref_fnames is None:
            raise ValueError(
                "ref_fnames is required when reference_index is not provided."
            )
        reference_index = ReferenceIndex.from_sources(ref_fnames, price_list_df)

    comms = Communicator(
        adhoc_models,
        price_list_df,
        ref_fnames or [],
        reference_index=reference_index,
    )
    comms.write_comms_files()
