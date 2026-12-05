import asyncio
from typing import Never

import pytest
from polars import DataFrame
from pydantic import ValidationError

from data_aggregator._exporter import export
from data_aggregator.provider.config import (
  AggregatorProviderConfig,
  DataCollectorConfigBase,
  DataExporterConfigBase,
  DataProviderConfigBase,
)
from data_aggregator.provider.core import Capability, DataProvider
from data_aggregator.provider.registry import ProviderRegistry


class ExportConfig(DataExporterConfigBase):
  format: str


class ExampleProvider(DataProvider[DataProviderConfigBase, DataCollectorConfigBase, ExportConfig]):
  provider_type = "test"
  config_model = DataProviderConfigBase
  exporter_config_model = ExportConfig
  capabilities = frozenset({Capability.EXPORT})

  def __init__(self, name, config) -> None:
    super().__init__(name, config)
    self.calls = []
    self.started = asyncio.Event()
    self.release = asyncio.Event()

  async def export(self, data, name, exporter) -> None:
    self.calls.append((data, name, exporter))
    self.started.set()
    await self.release.wait()


def make_registry(exporters):
  config = AggregatorProviderConfig.model_validate(
    {"providers": {"test": {"one": {}, "two": {}}}, "collectors": {}, "exporters": exporters},
  )
  registry = ProviderRegistry()
  registry.classes["test"] = ExampleProvider
  registry.resolve(config)
  return config, registry


@pytest.mark.asyncio
async def test_export_validates_custom_models_and_runs_concurrently() -> None:
  config, registry = make_registry(
    {
      "first": {"provider": "test:one", "format": "csv"},
      "second": {"provider": "test:two", "format": "json", "target": "out.json"},
    },
  )
  first = registry.providers["test", "one"]
  second = registry.providers["test", "two"]
  data = DataFrame()
  task = asyncio.create_task(export(data, config, registry))
  try:
    await asyncio.wait_for(asyncio.gather(first.started.wait(), second.started.wait()), timeout=1)
  finally:
    first.release.set()
    second.release.set()
  await task
  assert first.calls == [(data, "first", ExportConfig(provider="test:one", target="first", format="csv"))]
  assert second.calls == [(data, "second", ExportConfig(provider="test:two", target="out.json", format="json"))]


@pytest.mark.asyncio
async def test_invalid_exporter_prevents_all_provider_calls() -> None:
  config, registry = make_registry(
    {
      "first": {"provider": "test:one", "format": "csv"},
      "second": {"provider": "test:two"},
    },
  )
  with pytest.raises(ValidationError):
    await export(DataFrame(), config, registry)
  assert not registry.providers["test", "one"].calls
  assert not registry.providers["test", "two"].calls


@pytest.mark.asyncio
async def test_export_waits_for_all_and_propagates_failures() -> None:
  config, registry = make_registry(
    {
      "first": {"provider": "test:one", "format": "csv"},
      "second": {"provider": "test:two", "format": "json"},
    },
  )
  first = registry.providers["test", "one"]
  second = registry.providers["test", "two"]
  calls = []

  async def fail(data, name, exporter) -> Never:
    calls.append(name)
    await asyncio.sleep(5)
    raise ValueError("failed")

  first.export = fail
  task = asyncio.create_task(export(DataFrame(), config, registry))
  try:
    await asyncio.wait_for(second.started.wait(), timeout=1)
    await asyncio.sleep(0)
    assert not task.done()
  finally:
    second.release.set()
  with pytest.raises(ExceptionGroup, match="Export failed") as exc:
    await task
  assert isinstance(exc.value.exceptions[0], ValueError)
  assert calls == ["first"]
  assert len(second.calls) == 1
