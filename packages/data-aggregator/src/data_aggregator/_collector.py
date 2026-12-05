import asyncio
import logging

from polars import DataFrame
from pydantic import BaseModel

from data_aggregator.provider.config import AggregatorProviderConfig, DataCoreConfig, DataProviderRefConfig
from data_aggregator.provider.registry import ProviderRegistry


async def collect(config: AggregatorProviderConfig, registry: ProviderRegistry) -> dict[str, DataFrame]:
  logger = logging.getLogger(__name__)
  collectors = []

  for c_name, c_config in config.collectors.items():
    logger.info("Processing collector: %s", c_name)
    raw = c_config.model_dump() if isinstance(c_config, BaseModel) else c_config
    ref = DataCoreConfig.model_validate(raw).get_provider_ref()
    if not isinstance(ref, DataProviderRefConfig):
      msg = "provider reference must be a DataProviderRefConfig"
      raise TypeError(msg)
    provider = registry.providers[ref.type, ref.name]
    collector = provider.validate_collector_config(raw)
    if not collector.source:
      collector = collector.model_copy(update={"source": c_name})
    collectors.append((c_name, provider, collector))

  results = await asyncio.gather(
    *(provider.collect(name, collector) for name, provider, collector in collectors), return_exceptions=True,
  )
  errors = [result for result in results if isinstance(result, BaseException)]
  if errors:
    msg = "Collection failed"
    raise BaseExceptionGroup(msg, errors)
  return {
    name: result
    for (name, _, _), result in zip(collectors, results, strict=True)
    if not isinstance(result, BaseException)
  }
