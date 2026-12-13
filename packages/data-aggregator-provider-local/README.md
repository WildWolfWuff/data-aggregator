# data-aggregator-provider-local

Local data provider plugin for the [Data Aggregator](../../README.md).

The local provider works with **static data defined directly in the configuration**.
It is useful for tests, small fixed data sets, and for trying out processing
pipelines without an external data source.

## Capabilities

- `COLLECT` – returns the tables defined under the collector's `data` key as
  Polars `DataFrame`s.
- `EXPORT` – prints the processed result to the console, either in the default
  Polars format or as JSON.

## Installation

The package is part of this `uv` workspace:

```sh
uv sync --package data-aggregator-provider-local
```

To use it as a plugin in a different environment, install it by name:

```sh
uv pip install data-aggregator-provider-local
```

The provider is discovered through its entry point (type `local`). Make sure the
package is installed into the environment the aggregator runs in.

## Configuration

A collector of the local provider needs a `data` mapping. Each key is the table
name (used as the key in the data dictionary handed to the processing script),
and its value is a column → list of values mapping.

An exporter of the local provider can set `asjson` to print the result as JSON
instead of the default table output.

```yaml
aggregator: "local-demo"

providers:
  local:
    sample: {}                     # provider config, empty for the local provider

collectors:
  employees:
    provider: "local:sample"       # reference to the local provider
    source: "employees"
    data:
      employees:                   # table name = key in the processing script
        name: ["Alice", "Bob"]
        age: [30, 25]
        department: ["Sales", "IT"]

exporters:
  console:
    provider: "local:sample"       # reference to the local provider
    target: "console"
    asjson: true                   # print the result as JSON
```

### Configuration reference

| Key      | Location  | Type    | Description                                              |
| -------- | --------- | ------- | -------------------------------------------------------- |
| `data`   | collector | `dict`  | **Required.** Mapping of table name → column → values.  |
| `asjson` | exporter  | `bool`  | Print the exported data as JSON instead of the table format. |

Both collector and exporter also inherit the common fields `provider`
(reference in the form `type:name`) and `source`/`target`.

## Example processing script

The processing script receives one entry per configured table name:

```python
def process(data: dict[str, polars.DataFrame]) -> polars.DataFrame:
    employees = data["employees"]
    return employees.filter(pl.col("age") > 26)
```

For the example configuration above, running the aggregator prints the result
as JSON:

```json
{"name": ["Alice"], "age": [30], "department": ["Sales"]}
```

## Testing

```sh
uv run pytest packages/data-aggregator-provider-local/tests
```
