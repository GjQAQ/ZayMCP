"""Export a Matrix Spot Diagram."""

import typing

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = [
    'export_matrix_spot',
]


@mcp_server.server.tool(
    description=(
        'Export a Matrix Spot Diagram to `.npz`, `.mat`, and/or `.png`. '
        '`paths` lists full output paths, and each extension selects a format. '
        '`field` and `wavelength` accept one number, a list, or `None` for every field or wavelength. '
        'Fields are rows and wavelengths are columns. '
    ),
)
def export_matrix_spot(
    ctx: mcp.server.mcpserver.Context,
    paths: list[str],
    field: int | list[int] | None = None,
    wavelength: int | list[int] | None = None,
    ray_density: int = 6,
    pattern: typing.Literal[
        'Square',
        'Hexapolar',
        'Dithered',
    ] = 'Hexapolar',
    refer_to: typing.Literal[
        'ChiefRay',
        'Centroid',
        'Middle',
        'Vertex',
    ] = 'ChiefRay',
    ignore_lateral_color: bool = False,
    surface: int | None = None,
) -> dict[str, object]:
    """
    Export a Matrix Spot Diagram for the selected fields and wavelengths.

    ``field`` and ``wavelength`` are 1-based. ``None`` selects every field or wavelength.
    The data shape is ``(len(field), len(wavelength), ray)``.
    Ray coordinates are in micrometers; a ray that does not reach the surface is ``NaN``.
    ``.npz`` and ``.mat`` store ``rays_x``, ``rays_y``, ``pupil_x``, ``pupil_y``,
    ``fields``, ``wavelengths``, ``rms_radius``, ``geo_radius``, ``reference_x``,
    ``reference_y``, ``units``, and the settings.
    ``.png`` draws one spot diagram per field and wavelength, with fields as rows and
    wavelengths as columns.

    :param paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
    :param field: 1-based field number, a list of them, or ``None`` for every field.
    :param wavelength: 1-based wavelength number, a list of them, or ``None`` for every wavelength.
    :param ray_density: Number of rings or points in the pupil pattern. An integer from 1 to 64.
    :param pattern: ``Square``, ``Hexapolar``, or ``Dithered``.
    :param refer_to: ``ChiefRay``, ``Centroid``, ``Middle``, or ``Vertex``.
    :param ignore_lateral_color: Reference each field and wavelength independently.
    :param surface: Surface number, or ``None`` for the image surface.
    :returns:
        * **shape** -- ``[number of fields, number of wavelengths, number of rays]``.
        * **fields** -- Field numbers in the export.
        * **wavelengths** -- Wavelength numbers in the export.
    :rtype: dict[str, object]
    :raises ValueError: A path, field, wavelength, density, pattern, reference, surface, or setting cannot be used, or the analysis fails.
    """

    return mcp_server.read(
        ctx,
        lambda session: session.analysis.export_matrix_spot(
            paths,
            field,
            wavelength,
            ray_density,
            pattern,
            refer_to,
            ignore_lateral_color,
            surface,
        ),
    )
