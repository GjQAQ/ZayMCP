"""Open an existing lens and return its identity."""

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = ['open_lens']


@mcp_server.server.tool(
    description=(
        'Open an existing .zmx or .zos lens file by full path and return its metadata. '
        'Refuse to replace a lens with unsaved changes unless `discard_changes` is true.'
    ),
)
def open_lens(
    ctx: mcp.server.mcpserver.Context,
    path: str,
    discard_changes: bool = False,
) -> dict[str, str | bool]:
    """
    Open a lens file in the connected OpticStudio window.

    :param path: Full path of an existing ``.zmx`` or ``.zos`` file.
    :param discard_changes: Allow discarding unsaved changes to the current lens.
    :returns: The same fields as :func:`~zaymcp.tools.file.lens.save.get_lens_metadata`.
    :rtype: dict[str, str | bool]
    :raises ValueError: The path is invalid, unsaved changes prevent replacement, or loading fails.
    """

    return mcp_server.read(
        ctx, lambda session: session.open_lens(path, discard_changes)
    )
