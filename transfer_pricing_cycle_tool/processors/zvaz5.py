from pathlib import Path
from typing import Mapping

import pandas as pd

from transfer_pricing_cycle_tool.config import ZvazConfig


class ZvazService:
    def __init__(
        self,
        fname: Path | None,
        config: ZvazConfig,
        df: pd.DataFrame | None = None,
        column_map: Mapping[str, str] | None = None,
    ) -> None:
        self.fname = fname
        self.config = config
        self.column_map = dict(column_map) if column_map is not None else None

        if df is not None:
            self.df = df.reset_index(drop=True)
        elif fname is not None:
            self.df = self.from_excel(fname, self.config.sheet_name)
        else:
            raise ValueError("Either fname or df must be provided.")

    def from_excel(self, fname: Path, sheet_name: str) -> pd.DataFrame:
        xdf = pd.read_excel(fname, sheet_name=sheet_name)
        xdf = xdf[xdf["Created by"].isin(self.config.team_members)]  # type: ignore
        xdf = xdf[xdf["Condition type"] == "PI01"]  # type: ignore
        xdf = xdf.reset_index(drop=True)  # type: ignore

        return xdf  # type:ignore

    def get_currency(
        self, sending: str, receiving: str, material_code: int
    ) -> str | None:
        if self.column_map is None:
            columns = list(self.df.columns)
            sending_col = [c for c in columns if "sending" in c.lower()][0]
            receiving_col = [c for c in columns if "receiving" in c.lower()][0]
            material_col = [c for c in columns if "material" in c.lower()][0]
            curr_col = [c for c in columns if "currency" in c.lower()][0]
        else:
            sending_col = self.column_map["sending"]
            receiving_col = self.column_map["receiving"]
            material_col = self.column_map["material"]
            curr_col = self.column_map["currency"]

        try:
            t = self.df[  # type:ignore
                (self.df[sending_col] == sending)
                & (self.df[receiving_col] == receiving)
                & (self.df[material_col] == material_code)
            ][curr_col]
            return t.iloc[0].upper()  # type:ignore
        except IndexError:
            return None
