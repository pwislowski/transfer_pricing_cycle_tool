from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict

import inquirer
import pandas as pd

from transfer_pricing_cycle_tool.config import ForexConfig


class ForexService:
    def __init__(
        self,
        fname: Path | None,
        config: ForexConfig,
        df: pd.DataFrame | None = None,
        fallback_provider: Callable[[str], str] | None = None,
    ):
        self.fname = fname
        self.config = config
        self.fallback: Dict[str, str] = {}
        self.fallback_provider = fallback_provider

        # initialize
        if df is not None:
            self.df = df.reset_index(drop=True)
        elif fname is not None:
            self.df = self.from_excel(fname, self.config.sheet_name)
        else:
            raise ValueError("Either fname or df must be provided.")

    def from_excel(self, fname: Path, sheet_name: str) -> pd.DataFrame:
        xdf = pd.read_excel(fname, sheet_name=sheet_name)

        headers = xdf.iloc[4, 2:10].values
        xdf = xdf.iloc[5:, 2:10]
        xdf.columns = headers
        xdf = xdf.dropna()

        for col in list(xdf.columns):
            try:
                xdf[col] = xdf[col].astype(float)
            except ValueError:
                continue

        xdf = xdf.reset_index(drop=True)

        return xdf

    def get_projected_rate(self, target: str) -> float:
        """Returns {Target}/CHF"""
        col = "P Rate"
        target = target.upper()

        # there's two `P Rate`, the latter relates to the current CY
        ret = self.df[self.df["ISO"] == target][col].iloc[:, 1].iloc[0]  # type:ignore

        if TYPE_CHECKING:
            assert isinstance(ret, float)

        return ret

    def currency_check(self, oth: str) -> bool:
        avaialble = self.df["ISO"].values  # type:ignore

        return oth.upper() in avaialble

    def _prompt_currency(self, entity: str) -> str:
        if self.fallback_provider is not None:
            currency = self.fallback_provider(entity)
            if not self.currency_check(currency):
                raise ValueError(f"Provided currency {currency} is not valid.")
            return currency

        key = "fx"
        questions = [
            inquirer.Text(key, message=f"Provide a currency for the selling {entity}")
        ]

        answers = inquirer.prompt(questions)
        if TYPE_CHECKING:
            assert answers is dict

        currency = answers[key]

        if not self.currency_check(currency):
            return self._prompt_currency(entity)

        return currency

    def get_fallback_currency(self, sending: str) -> str:
        if sending not in self.fallback:
            self.fallback[sending] = self._prompt_currency(sending)

        return self.fallback[sending]
