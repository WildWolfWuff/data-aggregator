"""Local data provider plugin.

This provider handles usage of a local static data source and prints the output to the console.
"""

import json
from typing import Annotated, ClassVar

from polars import DataFrame
from pydantic import Field

from data_aggregator.provider import Capability, DataProvider
from data_aggregator.provider.core import (
  DataCollectorConfigBase,
  DataExporterConfigBase,
  DataProviderConfigBase,
)


class LocalProviderConfig(DataProviderConfigBase):
  """Configuration for the local data provider."""


class LocalCollectorConfig(DataCollectorConfigBase):
  """Configuration for the local data collector."""

  data: Annotated[dict[str, dict[str, list]], Field(description="Local data values")]


class LocalExporterConfig(DataExporterConfigBase):
  """Configuration for the local data exporter."""

  asjson: Annotated[bool, Field(description="Write output as JSON")]


class LocalProvider(
  DataProvider[
    LocalProviderConfig,
    LocalCollectorConfig,
    LocalExporterConfig,
  ],
):
  """This provider handles static data from the configuration."""

  provider_type: ClassVar[str] = "local"
  config_model: ClassVar[type[DataProviderConfigBase]] = LocalProviderConfig
  collector_config_model: ClassVar[type[DataCollectorConfigBase]] = LocalCollectorConfig
  exporter_config_model: ClassVar[type[DataExporterConfigBase]] = LocalExporterConfig
  capabilities: ClassVar[frozenset[Capability]] = frozenset({Capability.COLLECT, Capability.EXPORT})

  async def collect(self, name: str, collector: LocalCollectorConfig) -> dict[str, DataFrame]:
    """Collect configured local tables.

    Args:
      name: Name of the collection operation.
      collector: Configuration containing the tables and rows to collect.

    Returns:
      A mapping of table names to collected data frames.
    """
    logger = self.logger.getChild(name)
    result: dict[str, DataFrame] = {}
    for table_name, table_data in collector.data.items():
      result[table_name] = DataFrame(table_data)
      logger.debug("Collected table '%s' with %d rows", table_name, len(result[table_name]))
    return result

  async def export(self, data: DataFrame, name: str, exporter: LocalExporterConfig) -> None:
    """Export a data frame through the local provider.

    The export prints the data to the console, either as JSON or in the default format depending on the configuration.

    Args:
      data: Data frame to export.
      name: Name of the export operation.
      exporter: Configuration controlling the export format.
    """
    logger = self.logger.getChild(name)
    if exporter.asjson:
      logger.debug("Exporting data as JSON")
      print(json.dumps(data.to_dict(as_series=False)))  # ruff: ignore[print]
    else:
      print(data)  # ruff: ignore[print]
      logger.debug("Exporting data in default format")
