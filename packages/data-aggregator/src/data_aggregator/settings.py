"""Combined settings model for the data aggregator runtime."""

from data_aggregator.core.settings import AggregatorConfig, AggregatorSettingsBase
from data_aggregator.processing.config import AggregatorDataProcessingConfig
from data_aggregator.provider.config import (
  AggregatorProviderConfig,
)


class AggregatorSettings(
  AggregatorSettingsBase,
  AggregatorDataProcessingConfig,
  AggregatorConfig,
  AggregatorProviderConfig,
):
  """Settings for provider configuration and data processing."""
