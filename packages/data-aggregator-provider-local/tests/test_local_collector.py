import pytest

from data_aggregator.provider.local import (
  LocalCollectorConfig,
  LocalProvider,
  LocalProviderConfig,
)


@pytest.mark.asyncio
async def test_collect_converts_each_table_to_a_dataframe() -> None:
  provider = LocalProvider("test", LocalProviderConfig())
  collector = LocalCollectorConfig(
    provider="local:test",
    data={
      "users": {"id": [1, 2], "name": ["Ada", "Lin"]},
      "scores": {"value": [8, 10]},
    },
  )

  result = await provider.collect("fixture", collector)

  assert set(result) == {"users", "scores"}
  assert result["users"].to_dict(as_series=False) == {"id": [1, 2], "name": ["Ada", "Lin"]}
  assert result["scores"].to_dict(as_series=False) == {"value": [8, 10]}


@pytest.mark.asyncio
async def test_collect_returns_empty_mapping_when_no_tables_are_configured() -> None:
  provider = LocalProvider("test", LocalProviderConfig())
  collector = LocalCollectorConfig(provider="local:test", data={})

  assert await provider.collect("fixture", collector) == {}


@pytest.mark.asyncio
async def test_collect_preserves_empty_tables() -> None:
  provider = LocalProvider("test", LocalProviderConfig())
  collector = LocalCollectorConfig(provider="local:test", data={"empty": {"value": []}})

  result = await provider.collect("fixture", collector)

  assert result["empty"].columns == ["value"]
  assert result["empty"].height == 0
