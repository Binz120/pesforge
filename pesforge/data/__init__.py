"""Packaged static JSON data for PESForge."""
from importlib import resources


def read_data(name: str) -> bytes:
    """Return raw bytes of a packaged data file from `pesforge/data/`."""
    return resources.files(__package__).joinpath(name).read_bytes()
