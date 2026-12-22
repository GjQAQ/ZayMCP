"""Export an FFT MTF."""

import typing

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = [
    'export_fft_mtf',
]


@mcp_server.server.tool(
    description=(
        'Export an FFT MTF to `.npz`, `.mat`, and/or `.png`. '
        '`paths` lists full output paths, and each extension selects a format. '
        '`field` and `wavelength` accept one number or a list. '
        'The array shape is `(field, wavelength, frequency, series)`. '
    ),
)
def export_fft_mtf(
    ctx: mcp.server.mcpserver.Context,
    paths: list[str],
    field: int | list[int] = 1,
    wavelength: int | list[int] = 1,
    sampling: int = 64,
    maximum_frequency: float | None = None,
    show_diffraction_limit: bool = False,
    mtf_type: typing.Literal[
        'Modulation',
        'Real',
        'Imaginary',
        'Phase',
        'SquareWave',
    ] = 'Modulation',
    use_polarization: bool = False,
    surface: int | None = None,
) -> dict[str, object]:
    """
    Export an FFT MTF for one or more fields and wavelengths.

    ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given.
    The data shape is ``(len(field), len(wavelength), frequency, series)``.
    ``.npz`` and ``.mat`` store ``data``, ``fields``, ``wavelengths``, ``frequencies``,
    ``series_labels``, ``x_label``, ``y_label``, and the settings.
    ``frequencies`` has shape ``(len(field), len(wavelength), frequency)``.
    ``series_labels`` names the columns of ``data``. With ``show_diffraction_limit``,
    the first two columns are the diffraction limit and the rest are the field.
    ``.png`` draws one subplot per combination, with fields as rows and wavelengths as
    columns; each subplot plots every series against spatial frequency.

    :param paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
    :param field: 1-based field number, or a list of them.
    :param wavelength: 1-based wavelength number, or a list of them.
    :param sampling: Pupil sampling grid size. One of 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, or 16384.
    :param maximum_frequency: Positive maximum frequency in MTF units. ``None`` leaves the analysis default, which is automatic.
    :param show_diffraction_limit: Include the diffraction-limit curves.
    :param mtf_type: ``Modulation``, ``Real``, ``Imaginary``, ``Phase``, or ``SquareWave``.
    :param use_polarization: Include polarization in the calculation.
    :param surface: Surface number, or ``None`` for the image surface.
    :returns:
        * **shape** -- ``[number of fields, number of wavelengths, number of frequencies, number of series]``.
        * **series_labels** -- Names of the series in ``data``.
    :rtype: dict[str, object]
    :raises ValueError: A path, field, wavelength, sampling, frequency, surface, or setting cannot be used, or the analysis fails.
    """

    return mcp_server.read(
        ctx,
        lambda session: session.analysis.export_fft_mtf(
            paths,
            field,
            wavelength,
            sampling,
            maximum_frequency,
            show_diffraction_limit,
            mtf_type,
            use_polarization,
            surface,
        ),
    )
