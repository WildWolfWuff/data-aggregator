"""Provider plugin contracts and validation helpers."""

import logging
from abc import ABC
from enum import StrEnum
from typing import Any, ClassVar

from data_aggregator.provider.config import (
  DataCollectorConfigBase,
  DataExporterConfigBase,
  DataProviderConfigBase,
)

PROVIDER_API_VERSION = 1
"""Version of the provider interface; bump on breaking changes."""

ENTRY_POINT_GROUP = "data_aggregator.providers"
"""Entry point group plugins use to register their DataProvider class."""


class Capability(StrEnum):
  """Operations a provider plugin supports."""

  COLLECT = "collect"
  EXPORT = "export"


class DataProvider[
  TConfig: DataProviderConfigBase = DataProviderConfigBase,
  TCollector: DataCollectorConfigBase = DataCollectorConfigBase,
  TExporter: DataExporterConfigBase = DataExporterConfigBase,
](ABC):
  """Base class for data provider plugins.

  Subclasses declare ``provider_type``, ``config_model``, ``api_version`` and ``capabilities``
  and override ``collect`` and/or ``export`` accordingly.

  Attributes:
    provider_type: Unique type name used to register the provider.
    config_model: Pydantic model used to validate provider configuration.
    collector_config_model: Model used to validate collector configuration.
    exporter_config_model: Model used to validate exporter configuration.
    api_version: Provider API version required for compatibility.
    capabilities: Operations implemented by the provider.
  """

  provider_type: ClassVar[str]
  config_model: ClassVar[type[DataProviderConfigBase]]
  collector_config_model: ClassVar[type[DataCollectorConfigBase]] = DataCollectorConfigBase
  exporter_config_model: ClassVar[type[DataExporterConfigBase]] = DataExporterConfigBase
  capabilities: ClassVar[frozenset[Capability]]
  api_version: ClassVar[int] = PROVIDER_API_VERSION

  def __init__(self, name: str, config: TConfig) -> None:
    """Create a provider instance with its name and validated configuration."""
    self.name = name
    self.config = config
    self.logger = logging.getLogger(f"data_aggregator.provider.{name}")
    self.logger.debug("Initialized provider '%s'", name)

  def validate_collector_config(self, config: object) -> TCollector:
    """Validate and parse a collector configuration.

    Returns:
      The parsed collector configuration.
    """
    return self.collector_config_model.model_validate(config)  # ty: ignore[invalid-return-type]

  def validate_exporter_config(self, config: object) -> TExporter:
    """Validate and parse an exporter configuration.

    Returns:
      The parsed exporter configuration.
    """
    return self.exporter_config_model.model_validate(config)  # ty: ignore[invalid-return-type]

  async def collect(self, name: str, collector: TCollector) -> Any:  # ruff: ignore[any-type]
    """Collect data for a named collector configuration."""
    msg = f"Provider '{self.provider_type}' cannot collect"
    raise NotImplementedError(msg)

  async def export(self, data: Any, name: str, exporter: TExporter) -> None:  # ruff: ignore[any-type]
    """Export data using a named exporter configuration."""
    msg = f"Provider '{self.provider_type}' cannot export"
    raise NotImplementedError(msg)

  async def close(self) -> None:  # ruff: ignore[no-self-use]
    """Release resources held by the provider."""
    return


def validate_provider_class(cls: object) -> list[str]:
  """Return the contract violations of a plugin class (empty if valid). Usable as plugin contract test."""
  if not (isinstance(cls, type) and issubclass(cls, DataProvider)):
    return [f"{cls!r} is not a DataProvider subclass"]
  errors: list[str] = [
    f"{cls.__name__}: missing '{attr}'"
    for attr in ("provider_type", "config_model", "capabilities")
    if not hasattr(cls, attr)
  ]
  if errors:
    return errors
  if cls.api_version != PROVIDER_API_VERSION:
    errors.append(f"{cls.__name__}: api_version {cls.api_version} != supported {PROVIDER_API_VERSION}")
  errors.extend(_validate_config_models(cls))
  caps = cls.capabilities
  if not caps or not all(isinstance(c, Capability) for c in caps):
    errors.append(f"{cls.__name__}: capabilities must be a non-empty set of Capability")
    return errors
  errors.extend(_validate_capability_overrides(cls, caps))
  return errors


def _validate_config_models(cls: type[DataProvider]) -> list[str]:
  errors: list[str] = []
  if not (isinstance(cls.config_model, type) and issubclass(cls.config_model, DataProviderConfigBase)):
    errors.append(f"{cls.__name__}: config_model must subclass DataProviderConfigBase")
  for attr, base in (
    ("collector_config_model", DataCollectorConfigBase),
    ("exporter_config_model", DataExporterConfigBase),
  ):
    model = getattr(cls, attr)
    if not (isinstance(model, type) and issubclass(model, base)):
      errors.append(f"{cls.__name__}: {attr} must subclass {base.__name__}")
  return errors


def _validate_capability_overrides(cls: type[DataProvider], caps: frozenset[Capability]) -> list[str]:
  errors: list[str] = []
  for cap, method in ((Capability.COLLECT, "collect"), (Capability.EXPORT, "export")):
    overridden = getattr(cls, method) is not getattr(DataProvider, method)
    if cap in caps and not overridden:
      errors.append(f"{cls.__name__}: declares '{cap}' but does not override {method}()")
    if cap not in caps and overridden:
      errors.append(f"{cls.__name__}: overrides {method}() but does not declare '{cap}'")
  return errors
