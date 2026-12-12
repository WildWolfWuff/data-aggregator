import pytest
from polars import DataFrame

from data_aggregator.processing.config import AggregatorDataProcessingConfig
from data_aggregator.processing.script.config import ScriptDataProcessorConfig
from data_aggregator.processing.service import execute_data_processing


@pytest.mark.asyncio
async def test_execute_data_processing_with_script() -> None:
  data = {"source": DataFrame({"value": [1, 2]})}
  config = AggregatorDataProcessingConfig(
    processing=ScriptDataProcessorConfig(
      content="def aggregate_data(data):\n  return data['source'].with_columns(value=data['source']['value'] * 2)\n",
    ),
  )

  result = await execute_data_processing(data, config)

  assert result["value"].to_list() == [2, 4]
