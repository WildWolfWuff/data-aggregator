import asyncio
import logging

from polars import DataFrame
from pydantic import BaseModel

from data_aggregator.provider.config import AggregatorProviderConfig, DataCoreConfig, DataProviderRefConfig
from data_aggregator.provider.registry import ProviderRegistry


async def export(data: DataFrame, config: AggregatorProviderConfig, registry: ProviderRegistry) -> None:
  logger = logging.getLogger(__name__)
  exporters = []

  for name, e_config in config.exporters.items():
    logger.info("Processing exporter: %s", name)
    raw = e_config.model_dump() if isinstance(e_config, BaseModel) else e_config
    ref = DataCoreConfig.model_validate(raw).get_provider_ref()
    if not isinstance(ref, DataProviderRefConfig):
      msg = "provider reference must be a DataProviderRefConfig"
      raise TypeError(msg)
    provider = registry.providers[ref.type, ref.name]
    exporter = provider.validate_exporter_config(raw)
    if not exporter.target:
      exporter = exporter.model_copy(update={"target": name})
    exporters.append((name, provider, exporter))

  results = await asyncio.gather(
    *(provider.export(data, name, exporter) for name, provider, exporter in exporters),
    return_exceptions=True,
  )
  errors = [result for result in results if isinstance(result, BaseException)]
  if errors:
    msg = "Export failed"
    raise BaseExceptionGroup(msg, errors)
