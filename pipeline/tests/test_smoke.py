"""Smoke tests for mool-pipeline CLI."""

from mool_pipeline.cli import main


def test_cli_seed_smoke() -> None:
    """Verify CLI parser accepts seed subcommand."""
    assert main(["seed", "--rows", "100", "--seed", "1"]) == 0
