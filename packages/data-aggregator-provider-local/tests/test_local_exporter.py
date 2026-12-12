import json

import pytest
from polars import DataFrame

from data_aggregator.provider.local import (
  LocalExporterConfig,
  LocalProvider,
  LocalProviderConfig,
)


@pytest.mark.asyncio
async def test_export_writes_valid_json(capsys: pytest.CaptureFixture[str]) -> None:
  provider = LocalProvider("test", LocalProviderConfig())
  data = DataFrame({"id": [1, 2], "name": ["Ada", "Lin"]})
  exporter = LocalExporterConfig(provider="local:test", asjson=True)

  await provider.export(data, "fixture", exporter)

  assert json.loads(capsys.readouterr().out) == {"id": [1, 2], "name": ["Ada", "Lin"]}


@pytest.mark.asyncio
async def test_export_writes_dataframe_in_default_format(capsys: pytest.CaptureFixture[str]) -> None:
  provider = LocalProvider("test", LocalProviderConfig())
  data = DataFrame({"id": [1, 2], "name": ["Ada", "Lin"]})
  exporter = LocalExporterConfig(provider="local:test", asjson=False)

  await provider.export(data, "fixture", exporter)

  assert capsys.readouterr().out == f"{data}\n"
