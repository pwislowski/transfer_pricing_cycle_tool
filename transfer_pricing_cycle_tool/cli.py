import logging
from pathlib import Path

from pydantic import AliasChoices, BaseModel, Field
from pydantic_settings import (
    CliApp,
    CliPositionalArg,
    CliSubCommand,
    SettingsConfigDict,
)

from transfer_pricing_cycle_tool.logging import configure_logging, get_logger
from transfer_pricing_cycle_tool.processors.communicator import (
    write_comms,
    write_sap_upload,
)
from transfer_pricing_cycle_tool.processors.forex import ForexService
from transfer_pricing_cycle_tool.processors.price_list import TransferPriceList
from transfer_pricing_cycle_tool.processors.zvaz5 import ZvazService

from .config import forex_config, price_list_config, zvaz_config


class Sap(BaseModel):
    model_config = SettingsConfigDict(extra="forbid")

    fname: CliPositionalArg[Path]

    def cli_cmd(self) -> None:
        tp_list = _build_tp_list(self.fname)
        write_sap_upload(tp_list)
        total_items = len(tp_list.df_input)
        processed_items = total_items - tp_list.skipped_items
        get_logger(__name__).warning(
            "sap_upload_stats",
            total_items=total_items,
            processed_items=processed_items,
            skipped_items=tp_list.skipped_items,
        )


class Comms(BaseModel):
    fname: CliPositionalArg[Path]
    fname_refds: list[Path] = Field(
        min_length=1,
        validation_alias=AliasChoices("ref", "fname_refds"),
        serialization_alias="ref",
    )

    def cli_cmd(self) -> None:
        tp_list = _build_tp_list(self.fname)
        adhoc_models = tp_list.build_adhoc_models()
        write_comms(adhoc_models, tp_list.df_input, [str(p) for p in self.fname_refds])


class Full(BaseModel):
    fname: CliPositionalArg[Path]
    fname_refds: list[Path] = Field(
        min_length=1,
        validation_alias=AliasChoices("ref", "fname_refds"),
        serialization_alias="ref",
    )

    def cli_cmd(self) -> None:
        tp_list = _build_tp_list(self.fname)
        write_sap_upload(tp_list)
        total_items = len(tp_list.df_input)
        processed_items = total_items - tp_list.skipped_items
        get_logger(__name__).warning(
            "sap_upload_stats",
            total_items=total_items,
            processed_items=processed_items,
            skipped_items=tp_list.skipped_items,
        )
        adhoc_models = tp_list.build_adhoc_models()
        write_comms(adhoc_models, tp_list.df_input, [str(p) for p in self.fname_refds])


class Tool(BaseModel, cli_prog_name="pricing_cycle_tool"):
    sap: CliSubCommand[Sap]
    comms: CliSubCommand[Comms]
    full: CliSubCommand[Full]

    def cli_cmd(self) -> None:
        CliApp.run_subcommand(self)


def _build_tp_list(fname: Path) -> TransferPriceList:
    forex_service = ForexService(fname, forex_config)
    zvaz_service = ZvazService(fname, zvaz_config)

    return TransferPriceList(
        fname,
        forex_service=forex_service,
        zvaz_service=zvaz_service,
        config=price_list_config,
    )


def main():
    configure_logging(level=logging.WARNING)
    CliApp.run(Tool)


if __name__ == "__main__":
    import sys

    sys.exit(main())
