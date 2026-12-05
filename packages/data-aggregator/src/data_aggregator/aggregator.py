"""Top-level orchestration for a data aggregation run."""

from data_aggregator.processing.service import execute_data_processing
from data_aggregator.provider import ProviderRegistry
from data_aggregator.settings import AggregatorSettings

from ._collector import collect
from ._exporter import export


async def execute_aggregator() -> None:
  """Collect, process, and export data using the configured providers."""
  settings = AggregatorSettings()

  registry = ProviderRegistry.load(settings.plugins)
  registry.resolve(settings)

  data = await collect(settings, registry)
  result = await execute_data_processing(data, settings)
  await export(result, settings, registry)
