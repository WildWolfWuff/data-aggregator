"""Configuration models for data processing."""

from collections.abc import Callable
from types import CoroutineType
from typing import Annotated, Any

from polars import DataFrame
from pydantic import BaseModel, Field

from .script.config import ScriptDataProcessorConfig


class AggregatorDataProcessingConfig(BaseModel):
  """Configuration selecting the data processor to run."""

  processing: Annotated[
    ScriptDataProcessorConfig,
    Field(discriminator="type", description="The processing configuration"),
  ]


type ProcessingFunc = Callable[[dict[str, DataFrame], ScriptDataProcessorConfig], CoroutineType[Any, Any, DataFrame]]
