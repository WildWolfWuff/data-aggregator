from unittest.mock import AsyncMock, Mock

import pytest

from data_aggregator import aggregator


@pytest.mark.asyncio
async def test_execute_aggregator_passes_collected_data_to_processing(monkeypatch) -> None:
  settings = Mock(name="settings")
  registry = Mock(name="registry")
  data = {"source": object()}
  collector = AsyncMock(return_value=data)
  processor = AsyncMock()
  exporter = AsyncMock()
  monkeypatch.setattr(aggregator, "AggregatorSettings", Mock(return_value=settings))
  monkeypatch.setattr(aggregator.ProviderRegistry, "load", Mock(return_value=registry))
  monkeypatch.setattr(aggregator, "collect", collector)
  monkeypatch.setattr(aggregator, "execute_data_processing", processor)
  monkeypatch.setattr(aggregator, "export", exporter)

  await aggregator.execute_aggregator()

  registry.resolve.assert_called_once_with(settings)
  collector.assert_awaited_once_with(settings, registry)
  processor.assert_awaited_once_with(data, settings)
  exporter.assert_awaited_once_with(processor.return_value, settings, registry)


@pytest.mark.asyncio
async def test_execute_aggregator_propagates_collection_failure(monkeypatch) -> None:
  settings = Mock(name="settings")
  registry = Mock(name="registry")
  processor = AsyncMock()
  monkeypatch.setattr(aggregator, "AggregatorSettings", Mock(return_value=settings))
  monkeypatch.setattr(aggregator.ProviderRegistry, "load", Mock(return_value=registry))
  monkeypatch.setattr(aggregator, "collect", AsyncMock(side_effect=ValueError("collection failed")))
  monkeypatch.setattr(aggregator, "execute_data_processing", processor)

  with pytest.raises(ValueError, match="collection failed"):
    await aggregator.execute_aggregator()
  processor.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_aggregator_propagates_export_validation_failure(monkeypatch) -> None:
  settings = Mock(name="settings")
  registry = Mock(name="registry")
  monkeypatch.setattr(aggregator, "AggregatorSettings", Mock(return_value=settings))
  monkeypatch.setattr(aggregator.ProviderRegistry, "load", Mock(return_value=registry))
  monkeypatch.setattr(aggregator, "collect", AsyncMock(return_value={}))
  monkeypatch.setattr(aggregator, "execute_data_processing", AsyncMock())
  monkeypatch.setattr(aggregator, "export", AsyncMock(side_effect=ValueError("invalid exporter")))

  with pytest.raises(ValueError, match="invalid exporter"):
    await aggregator.execute_aggregator()
