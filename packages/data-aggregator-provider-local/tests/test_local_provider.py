import pytest
from pydantic import ValidationError

from data_aggregator.provider.config import DataProviderRefConfig
from data_aggregator.provider.local import (
  LocalCollectorConfig,
  LocalExporterConfig,
)


def test_local_config_models_require_plugin_fields() -> None:
  with pytest.raises(ValidationError):
    LocalCollectorConfig(provider="local:test")
  with pytest.raises(ValidationError):
    LocalExporterConfig(provider="local:test")


def test_local_config_models_keep_inherited_defaults() -> None:
  collector = LocalCollectorConfig(provider="local:test", data={})
  exporter = LocalExporterConfig(provider="local:test", asjson=False)

  assert collector.source == ""
  assert collector.get_provider_ref() == DataProviderRefConfig(type="local", name="test")
  assert exporter.target == ""
