# Default: list available tasks
default:
    @just --list

# Install project dependencies (dev included)
install:
    @uv sync

# Tests
test:
    @uv run pytest

# Run the CLI
run COMMAND *ARGS:
    @uv run -m transfer_pricing_cycle_tool.cli {{ COMMAND }} {{ ARGS }}
