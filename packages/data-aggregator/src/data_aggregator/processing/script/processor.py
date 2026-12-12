"""Script data processor for handling python scripts.

That can be sourced from a URL or a local file, or provided as direct content.
The script must have a function named process that takes a dictionary of DataFrames and returns a DataFrame.

Scripts are statically validated and run with restricted builtins, which is defence in depth and not a sandbox.
"""

import asyncio
import inspect

from polars import DataFrame

from .config import ScriptDataProcessorConfig
from .errors import ScriptExecutionError
from .script_loader import load_aggregate_data_script
from .validation import PROCESS_FUNCTION_NAME


async def process_data(
  data: dict[str, DataFrame],
  config: ScriptDataProcessorConfig,
) -> DataFrame:
  """Load and execute the configured script against the collected data.

  Returns:
    The DataFrame returned by the configured script.

  Raises:
    ScriptExecutionError: If script execution fails or returns a non-DataFrame.
  """
  aggregate_data_func = await load_aggregate_data_script(config)

  try:
    result = await (
      aggregate_data_func(data)
      if inspect.iscoroutinefunction(aggregate_data_func)
      else asyncio.to_thread(aggregate_data_func, data)
    )
  except Exception as e:
    msg = f"script failed: {type(e).__name__}: {e}"
    raise ScriptExecutionError(msg) from e
  if not isinstance(result, DataFrame):
    msg = f"'{PROCESS_FUNCTION_NAME}' must return a DataFrame, got {type(result).__name__}"
    raise ScriptExecutionError(msg)
  return result
