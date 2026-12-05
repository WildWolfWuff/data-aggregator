import pytest
from polars import DataFrame

from data_aggregator.processing.script import (
  ScriptDataProcessorConfig,
  ScriptExecutionError,
  ScriptValidationError,
  process_data,
)

SCRIPT = """
import polars as pl

def aggregate_data(data):
  return pl.concat(data.values())
"""

DATA = {"a": DataFrame({"x": [1]}), "b": DataFrame({"x": [2]})}


@pytest.mark.asyncio
async def test_process_sync_content() -> None:
  result = await process_data(DATA, ScriptDataProcessorConfig(content=SCRIPT))
  assert result["x"].to_list() == [1, 2]


@pytest.mark.asyncio
async def test_process_async_content() -> None:
  script = """
async def aggregate_data(data):
  return data['a']
"""
  result = await process_data(DATA, ScriptDataProcessorConfig(content=script))
  assert result["x"].to_list() == [1]


@pytest.mark.asyncio
async def test_script_can_mutate_input_frames() -> None:
  script: str = """import polars as pl
def aggregate_data(data):
    data['a'] = data['a'].with_columns(x=pl.lit(99))
    return data['a']
"""

  data: dict[str, DataFrame] = {"a": DataFrame({"x": [1]}), "b": DataFrame({"x": [2]})}
  result: DataFrame = await process_data(data, ScriptDataProcessorConfig(content=script))
  assert data["a"]["x"].to_list() == [99]
  assert result["x"].to_list() == [99]


@pytest.mark.asyncio
async def test_runtime_import_guard() -> None:
  script = "import polars\ndef aggregate_data(d):\n  import os\n  return d\n"
  with pytest.raises(ScriptValidationError):
    await process_data(DATA, ScriptDataProcessorConfig(content=script))


@pytest.mark.asyncio
async def test_non_dataframe_result() -> None:
  with pytest.raises(ScriptExecutionError):
    await process_data(DATA, ScriptDataProcessorConfig(content="def aggregate_data(d):\n  return 1\n"))


@pytest.mark.asyncio
async def test_script_exception_wrapped() -> None:
  with pytest.raises(ScriptExecutionError):
    await process_data(DATA, ScriptDataProcessorConfig(content="def aggregate_data(d):\n  return 1 / 0\n"))
