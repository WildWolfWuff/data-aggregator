import asyncio
from typing import Never

import pytest
from polars import DataFrame
from pydantic import ValidationError

from data_aggregator._collector import collect
from data_aggregator.provider.config import AggregatorProviderConfig, DataCollectorConfigBase, DataProviderConfigBase
from data_aggregator.provider.core import Capability, DataProvider
from data_aggregator.provider.plugins import PluginLoadError
from data_aggregator.provider.registry import ProviderRegistry


class ProviderConfig(DataProviderConfigBase):
  value: int


class CollectorConfig(DataCollectorConfigBase):
  multiplier: int = 1


class ExampleProvider(DataProvider[ProviderConfig, CollectorConfig]):
  provider_type = "test"
  config_model = ProviderConfig
  collector_config_model = CollectorConfig
  capabilities = frozenset({Capability.COLLECT})

  def __init__(self, name, config) -> None:
    super().__init__(name, config)
    self.calls = []
    self.names = []
    self.started = asyncio.Event()
    self.release = asyncio.Event()

  async def collect(self, name, collector):
    self.names.append(name)
    self.calls.append(collector.source)
    self.started.set()
    await self.release.wait()
    return DataFrame({"source": [collector.source], "value": [self.config.value * collector.multiplier]})


def make_config(**overrides):
  return AggregatorProviderConfig.model_validate(
    {"providers": {"test": {"one": {"value": 1}, "two": {"value": 2}}}, "collectors": {}, "exporters": {}, **overrides},
  )


def make_registry(config):
  registry = ProviderRegistry()
  registry.classes["test"] = ExampleProvider
  registry.resolve(config)
  return registry


@pytest.mark.asyncio
async def test_collect_runs_providers_concurrently_and_defaults_source() -> None:
  config = make_config(
    collectors={
      "first": {"provider": "test:one", "multiplier": 3},
      "second": {"provider": "test:two", "source": "other"},
    },
  )
  registry = make_registry(config)
  first = registry.providers["test", "one"]
  second = registry.providers["test", "two"]
  task = asyncio.create_task(collect(config, registry))
  try:
    await asyncio.wait_for(asyncio.gather(first.started.wait(), second.started.wait()), timeout=1)
  finally:
    first.release.set()
    second.release.set()
  data = await task
  assert list(data) == ["first", "second"]
  assert first.names == ["first"]
  assert second.names == ["second"]
  assert data["first"].to_dict(as_series=False) == {"source": ["first"], "value": [3]}
  assert data["second"].to_dict(as_series=False) == {"source": ["other"], "value": [2]}


@pytest.mark.asyncio
async def test_collect_waits_for_all_and_does_not_retry_on_failure() -> None:
  config = make_config(collectors={"first": {"provider": "test:one"}, "second": {"provider": "test:two"}})
  registry = make_registry(config)
  first = registry.providers["test", "one"]
  second = registry.providers["test", "two"]
  calls = []

  async def fail(name, collector) -> Never:
    calls.append(collector.source)
    await asyncio.sleep(5)
    raise ValueError("failed")

  first.collect = fail
  task = asyncio.create_task(collect(config, registry))
  try:
    await asyncio.wait_for(second.started.wait(), timeout=1)
    await asyncio.sleep(0)
    assert not task.done()
  finally:
    second.release.set()
  with pytest.raises(ExceptionGroup, match="Collection failed") as exc:
    await task
  assert isinstance(exc.value.exceptions[0], ValueError)
  assert calls == ["first"]
  assert second.calls == ["second"]


@pytest.mark.asyncio
async def test_collect_empty() -> None:
  config = make_config(providers={})
  assert await collect(config, make_registry(config)) == {}


def test_provider_config_is_validated_during_resolution() -> None:
  config = make_config(providers={"test": {"one": {}}}, collectors={"first": {"provider": "test:one"}})
  with pytest.raises(PluginLoadError, match="invalid config"):
    make_registry(config)


@pytest.mark.asyncio
async def test_collect_accepts_collector_models() -> None:
  config = make_config(collectors={"first": DataCollectorConfigBase(provider="test:one", source="explicit")})
  registry = make_registry(config)
  registry.providers["test", "one"].release.set()
  assert (await collect(config, registry))["first"]["source"].to_list() == ["explicit"]


@pytest.mark.asyncio
async def test_collectors_can_share_a_provider() -> None:
  config = make_config(collectors={"first": {"provider": "test:one"}, "second": {"provider": "test:one"}})
  registry = make_registry(config)
  provider = registry.providers["test", "one"]
  provider.release.set()
  data = await collect(config, registry)
  assert provider.calls == ["first", "second"]
  assert data["first"]["source"].to_list() == ["first"]
  assert data["second"]["source"].to_list() == ["second"]


@pytest.mark.asyncio
async def test_invalid_collector_prevents_all_provider_calls() -> None:
  config = make_config(
    collectors={"first": {"provider": "test:one"}, "second": {"provider": "test:two", "multiplier": "invalid"}},
  )
  registry = make_registry(config)
  with pytest.raises(ValidationError):
    await collect(config, registry)
  assert not registry.providers["test", "one"].calls
  assert not registry.providers["test", "two"].calls
