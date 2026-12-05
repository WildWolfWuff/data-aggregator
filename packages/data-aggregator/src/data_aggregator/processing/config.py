"""Configuration models for data processing."""

from typing import Annotated

from pydantic import BaseModel, Field

from .script.config import ScriptDataProcessorConfig


class AggregatorDataProcessingConfig(BaseModel):
  """Configuration selecting the data processor to run."""

  processing: Annotated[
    ScriptDataProcessorConfig,
    Field(discriminator="type", description="The processing configuration"),
  ]
