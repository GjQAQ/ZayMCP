"""MCP server for Ansys Zemax OpticStudio."""

from importlib.metadata import version as _version

#: Installed ZayMCP version.
__version__: str = _version('zaymcp')
