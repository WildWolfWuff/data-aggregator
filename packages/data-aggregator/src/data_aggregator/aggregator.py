from data_aggregator._collector import collect
from data_aggregator._exporter import export
from data_aggregator.processing.service import execute_data_processing
from data_aggregator.provider import ProviderRegistry
from data_aggregator.settings import AggregatorSettings


async def execute_aggregator():

  settings = AggregatorSettings()

  registry = ProviderRegistry.load(settings.plugins)
  registry.resolve(settings)

  data = await collect(settings, registry)
  result = await execute_data_processing(data, settings)
  await export(result, settings, registry)
