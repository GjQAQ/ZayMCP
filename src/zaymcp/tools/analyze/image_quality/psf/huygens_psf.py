"""Export a Huygens PSF."""

import typing

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = [
    'export_huygens_psf',
]


@mcp_server.server.tool(
    description=(
        'Export a Huygens PSF to `.npz`, `.mat`, and/or `.png`. '
        '`paths` lists full output paths, and each extension selects a format. '
        '`field` and `wavelength` accept one number or a list; `wavelength=0` uses all active wavelengths. '
        'The array shape is `(field, wavelength, y, x)`. '
    ),
)
def export_huygens_psf(
    ctx: mcp.server.mcpserver.Context,
    paths: list[str],
    field: int | list[int] = 1,
    wavelength: int | list[int] = 1,
    pupil_sampling: int = 64,
    image_sampling: int = 256,
    image_delta: float | None = None,
    psf_type: typing.Literal[
        'Linear',
        'Log_Minus_1',
        'Log_Minus_2',
        'Log_Minus_3',
        'Log_Minus_4',
        'Log_Minus_5',
        'Real',
        'Imaginary',
        'Phase',
    ] = 'Linear',
    normalize: bool = True,
    use_polarization: bool = False,
    use_centroid: bool = False,
) -> dict[str, object]:
    """
    Export a Huygens PSF for one or more fields and wavelengths.

    ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given.
    ``wavelength=0`` combines all active wavelengths and must be used alone; ``wavelengths`` is then ``[0]``.
    The all-wavelength grid is OpticStudio's weighted combination of the active wavelengths.
    The data shape is ``(len(field), len(wavelength), Ny, Nx)``.
    ``.npz`` and ``.mat`` store ``data``, ``fields``, ``wavelengths``, ``x``, ``y``,
    ``image_delta``, and the settings.
    ``x`` and ``y`` have shape ``(len(field), len(wavelength), Nx)`` and
    ``(len(field), len(wavelength), Ny)``.
    ``image_delta`` has shape ``(len(field), len(wavelength))`` because OpticStudio
    chooses a spacing for each wavelength.
    ``.png`` draws one subplot per combination, with fields as rows and wavelengths as
    columns; the first row and first column carry the labels.

    :param paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
    :param field: 1-based field number, or a list of them.
    :param wavelength: 1-based wavelength number, or a list of them. 0 uses all active wavelengths and must be used alone.
    :param pupil_sampling: Pupil sampling grid size. One of 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, or 16384.
    :param image_sampling: Image sampling grid size. The same values as ``pupil_sampling``. This sets ``Ny`` and ``Nx``.
    :param image_delta: Image sampling spacing in micrometers. ``None`` keeps the value already in the analysis, which may differ by wavelength.
    :param psf_type: ``Linear``, ``Log_Minus_1`` through ``Log_Minus_5``, ``Real``, ``Imaginary``, or ``Phase``.
    :param normalize: Normalize the PSF to its peak.
    :param use_polarization: Include polarization in the calculation.
    :param use_centroid: Center the PSF on its centroid before sampling.
    :returns:
        * **shape** -- ``[number of fields, number of wavelengths, Ny, Nx]``.
    :rtype: dict[str, object]
    :raises ValueError: A path, field, wavelength, sampling, or setting cannot be used, or the analysis fails.
    """

    return mcp_server.read(
        ctx,
        lambda session: session.analysis.export_huygens_psf(
            paths,
            field,
            wavelength,
            pupil_sampling,
            image_sampling,
            image_delta,
            psf_type,
            normalize,
            use_polarization,
            use_centroid,
        ),
    )
