"""Solon: evidence-first policy debates, from topic to ruling."""

from importlib import metadata

try:
    __version__ = metadata.version("solon")
except metadata.PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]
