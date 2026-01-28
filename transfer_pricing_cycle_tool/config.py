from typing import Annotated, List

from pydantic import BaseModel, StringConstraints
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)


class DefaultCurrency(BaseModel):
    company_code: Annotated[
        str, StringConstraints(pattern=r"^[a-zA-Z]{2}\d{2}$", to_upper=True)
    ]
    ticker: Annotated[str, StringConstraints(pattern=r"^[a-zA-Z]{3}$", to_upper=True)]


class PriceListConfig(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file="config.yaml", yaml_file_encoding="utf-8", extra="ignore"
    )

    sheet_name: str = "sheet_name"
    filter_on_column: str = "filter_column"
    filter_on_exclude_col: bool = True
    filter_on_condition: bool = False

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources = (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
        )
        try:
            yaml_source = YamlConfigSettingsSource(
                settings_cls, yaml_config_section="price_list_config"
            )
        except KeyError:
            return sources
        return (yaml_source, *sources)


class ZvazConfig(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file="config.yaml", yaml_file_encoding="utf-8", extra="ignore"
    )

    sheet_name: str = "sheet_name"
    team_members: List[str] = [
        "John Doe",
        "Jane Smith",
        "Alice Johnson",
    ]

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources = (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
        )
        try:
            yaml_source = YamlConfigSettingsSource(
                settings_cls, yaml_config_section="zvaz_config"
            )
        except KeyError:
            return sources
        return (yaml_source, *sources)


class ForexConfig(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file="config.yaml", yaml_file_encoding="utf-8", extra="ignore"
    )

    sheet_name: str = "sheet_name"
    default_currencies: List[DefaultCurrency] = []

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources = (
            init_settings,
            env_settings,
            dotenv_settings,
            file_secret_settings,
        )
        try:
            yaml_source = YamlConfigSettingsSource(
                settings_cls, yaml_config_section="forex_config"
            )
        except KeyError:
            return sources
        return (yaml_source, *sources)


price_list_config = PriceListConfig()
zvaz_config = ZvazConfig()
forex_config = ForexConfig()
