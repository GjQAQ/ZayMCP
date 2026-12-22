"""Export a Wavefront Map."""

import typing

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = [
    'export_wavefront_map',
]


@mcp_server.server.tool(
    description=(
        'Export a Wavefront Map to `.npz`, `.mat`, and/or `.png`. '
        '`paths` lists full output paths, and each extension selects a format. '
        '`field` and `wavelength` accept one number or a list. '
        'The array shape is `(field, wavelength, y, x)`. '
    ),
)
def export_wavefront_map(
    ctx: mcp.server.mcpserver.Context,
    paths: list[str],
    field: int | list[int] = 1,
    wavelength: int | list[int] = 1,
    sampling: int = 64,
    surface: int | None = None,
    remove_tilt: bool = False,
    reference_to_primary: bool = False,
    use_exit_pupil: bool = False,
    polarization: typing.Literal['None', 'Ex', 'Ey', 'Ez'] = 'None',
) -> dict[str, object]:
    """
    Export a Wavefront Map for one or more fields and wavelengths.

    ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given.
    The data shape is ``(len(field), len(wavelength), Ny, Nx)``.
    ``.npz`` and ``.mat`` store ``data``, ``fields``, ``wavelengths``, ``x``, ``y``,
    ``sampling``, ``remove_tilt``, ``reference_to_primary``, ``use_exit_pupil``,
    ``polarization``, ``x_label``, ``y_label``, and ``value_label``.
    ``x`` and ``y`` have shape ``(len(field), len(wavelength), Nx)`` and
    ``(len(field), len(wavelength), Ny)``.
    ``x_label``, ``y_label``, and ``value_label`` label the pupil axes and the values.
    Values are in waves.
    ``.png`` draws one subplot per combination, with fields as rows and wavelengths as
    columns, and uses a diverging color scale centered on zero.

    :param paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
    :param field: 1-based field number, or a list of them.
    :param wavelength: 1-based wavelength number, or a list of them.
    :param sampling: Pupil sampling grid size. One of 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, or 16384.
    :param surface: Surface number, or ``None`` for the image surface.
    :param remove_tilt: Remove the linear X and Y tilt from the data.
    :param reference_to_primary: Reference the wavefront to the primary wavelength's reference sphere.
    :param use_exit_pupil: Distort the pupil to the approximate exit pupil shape.
    :param polarization: ``None``, ``Ex``, ``Ey``, or ``Ez``. A component adds its polarization phase to the optical path difference.
    :returns:
        * **shape** -- ``[number of fields, number of wavelengths, Ny, Nx]``.
    :rtype: dict[str, object]
    :raises ValueError: A path, field, wavelength, sampling, surface, polarization, or setting cannot be used, or the analysis fails.
    """

    return mcp_server.read(
        ctx,
        lambda session: session.analysis.export_wavefront_map(
            paths,
            field,
            wavelength,
            sampling,
            surface,
            remove_tilt,
            reference_to_primary,
            use_exit_pupil,
            polarization,
        ),
    )
