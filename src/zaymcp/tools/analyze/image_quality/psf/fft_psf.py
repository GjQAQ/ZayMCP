"""Export an FFT PSF."""

import typing

import mcp.server.mcpserver

import zaymcp.server as mcp_server

__all__ = [
    'export_fft_psf',
]


@mcp_server.server.tool(
    description=(
        'Export an FFT PSF to `.npz`, `.mat`, and/or `.png`. '
        '`paths` lists full output paths, and each extension selects a format. '
        '`field` and `wavelength` accept one number or a list; `wavelength=0` uses all active wavelengths. '
        'The array shape is `(field, wavelength, y, x)`. '
    ),
)
def export_fft_psf(
    ctx: mcp.server.mcpserver.Context,
    paths: list[str],
    field: int | list[int] = 1,
    wavelength: int | list[int] = 1,
    pupil_sampling: int = 64,
    image_sampling: int = 256,
    image_delta: float | None = None,
    psf_type: typing.Literal[
        'Linear',
        'Log',
        'Phase',
        'Real',
        'Imaginary',
    ] = 'Linear',
    normalize: bool = True,
    use_polarization: bool = False,
    surface: int | None = None,
) -> dict[str, object]:
    """
    Export an FFT PSF for one or more fields and wavelengths.

    ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given.
    ``wavelength=0`` combines all active wavelengths and must be used alone; ``wavelengths`` is then ``[0]``.
    The data shape is ``(len(field), len(wavelength), Ny, Nx)``.
    ``pupil_sampling`` sets ``SampleSize`` and ``image_sampling`` sets ``OutputSize``.
    OpticStudio caps the output grid at twice ``pupil_sampling``, so ``Ny`` and ``Nx`` may be smaller than ``image_sampling``.
    ``surface`` is ``None`` for the image surface, or a surface number.
    ``.npz`` and ``.mat`` store ``data``, ``fields``, ``wavelengths``, ``x``, ``y``,
    ``image_delta``, and the settings, without ``use_centroid``.
    ``x`` and ``y`` have shape ``(len(field), len(wavelength), Nx)`` and
    ``(len(field), len(wavelength), Ny)``.
    ``image_delta`` has shape ``(len(field), len(wavelength))``.
    ``.png`` draws one subplot per combination, with fields as rows and wavelengths as
    columns; the first row and first column carry the labels.

    :param paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
    :param field: 1-based field number, or a list of them.
    :param wavelength: 1-based wavelength number, or a list of them. 0 uses all active wavelengths and must be used alone.
    :param pupil_sampling: Pupil sampling grid size. One of 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, or 16384.
    :param image_sampling: Output grid size. The same values as ``pupil_sampling``. The actual grid is capped at twice ``pupil_sampling``.
    :param image_delta: Image sampling spacing in micrometers. ``None`` keeps the value already in the analysis, which may differ by wavelength.
    :param psf_type: ``Linear``, ``Log``, ``Phase``, ``Real``, or ``Imaginary``.
    :param normalize: Normalize the PSF to its peak.
    :param use_polarization: Include polarization in the calculation.
    :param surface: Surface number, or ``None`` for the image surface.
    :returns:
        * **shape** -- ``[number of fields, number of wavelengths, Ny, Nx]``.
    :rtype: dict[str, object]
    :raises ValueError: A path, field, wavelength, sampling, surface, or setting cannot be used, or the analysis fails.
    """

    return mcp_server.read(
        ctx,
        lambda session: session.analysis.export_fft_psf(
            paths,
            field,
            wavelength,
            pupil_sampling,
            image_sampling,
            image_delta,
            psf_type,
            normalize,
            use_polarization,
            surface,
        ),
    )
