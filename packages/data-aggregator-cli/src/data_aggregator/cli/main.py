"""Command-line entry point for running the data aggregator."""

from asyncio import run

from data_aggregator.aggregator import execute_aggregator


def main() -> None:
  """Run the configured data aggregator."""
  run(execute_aggregator())


if __name__ == "__main__":
  main()
