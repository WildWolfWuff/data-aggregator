"""Dispatch data processing to the configured processor."""

from polars import DataFrame

from .config import AggregatorDataProcessingConfig, ProcessingFunc
from .script.config import ScriptDataProcessorConfig
from .script.processor import process_data


async def execute_data_processing(
  data: dict[str, DataFrame],
  processing_config: AggregatorDataProcessingConfig,
) -> DataFrame:
  """Run the selected processor and return its resulting DataFrame.

  Returns:
    The processed DataFrame.

  Raises:
    ValueError: If the processing configuration type is unsupported.
  """
  processing_func: ProcessingFunc | None = None
  if isinstance(processing_config.processing, ScriptDataProcessorConfig):
    processing_func = process_data

  if processing_func is None:
    msg = "Unsupported processing configuration type"
    raise ValueError(msg)
  return await processing_func(data, processing_config.processing)
