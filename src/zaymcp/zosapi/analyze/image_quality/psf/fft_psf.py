"""FFT PSF analysis window."""

import numpy

from zaymcp.zosapi.analyze.image_quality.export import (
    _boolean,
    _close_analysis,
    _export_paths,
    _grid_coordinates,
    _grid_values,
    _image_delta,
    _indices,
    _raise_analysis_message,
    _sampling,
    _surface,
    _wavelengths,
    _write_file,
)

#: Values of ``ZOSAPI.Analysis.Settings.Psf.FftPsfType``.
_PSF_TYPES: tuple[str, ...] = (
    'Linear',
    'Log',
    'Phase',
    'Real',
    'Imaginary',
)


def _psf_type(value: object) -> str:
    if not isinstance(value, str) or value not in _PSF_TYPES:
        choices = ', '.join(_PSF_TYPES)
        raise ValueError(f'psf_type must be one of: {choices}.')

    return value


def export_fft_psf(
    system,
    paths: object,
    field: object = 1,
    wavelength: object = 1,
    pupil_sampling: object = 64,
    image_sampling: object = 256,
    image_delta: object = None,
    psf_type: object = 'Linear',
    normalize: object = True,
    use_polarization: object = False,
    surface: object = None,
) -> dict[str, object]:
    """
    Export FFT PSF.

    :param system: Primary optical system on its owning STA thread.
    :param paths: Output file paths.
    :param field: Field selection.
    :param wavelength: Wavelength selection.
    :param pupil_sampling: Pupil grid size.
    :param image_sampling: Image grid size.
    :param image_delta: Image sample spacing.
    :param psf_type: PSF component.
    :param normalize: Normalize the PSF.
    :param use_polarization: Use polarization.
    :param surface: Surface selection.
    :returns: Export metadata and output paths.
    """

    files = _export_paths(paths)
    fields = _indices('field', field)
    wavelengths = _wavelengths(wavelength)
    pupil_size = _sampling('pupil_sampling', pupil_sampling)
    image_size = _sampling('image_sampling', image_sampling)
    delta = _image_delta(image_delta)
    psf_kind = _psf_type(psf_type)
    normalize = _boolean('normalize', normalize)
    use_polarization = _boolean('use_polarization', use_polarization)
    surface_number = _surface(surface)

    import ZOSAPI

    analysis = system.Analyses.New_Analysis_SettingsFirst(
        ZOSAPI.Analysis.AnalysisIDM.FftPsf
    )

    if analysis is None:
        raise ValueError('The FFT PSF could not be opened.')

    try:
        raw_settings = analysis.GetSettings()

        if raw_settings is None:
            raise ValueError('The FFT PSF settings could not be read.')

        settings = ZOSAPI.Analysis.Settings.Psf.IAS_FftPsf(raw_settings)
        settings.SampleSize = getattr(
            ZOSAPI.Analysis.Settings.Psf.PsfSampling,
            f'PsfS_{pupil_size}x{pupil_size}',
        )
        settings.OutputSize = getattr(
            ZOSAPI.Analysis.Settings.Psf.PsfSampling,
            f'PsfS_{image_size}x{image_size}',
        )
        settings.Type = getattr(ZOSAPI.Analysis.Settings.Psf.FftPsfType, psf_kind)
        settings.Normalize = normalize
        settings.UsePolarization = use_polarization
        settings.Rotation = ZOSAPI.Analysis.Settings.Psf.PsfRotation.CW0

        if delta is not None:
            settings.ImageDelta = delta

        if surface_number is None:
            _raise_analysis_message(settings.Surface.UseImageSurface(), 'FFT PSF')
        else:
            _raise_analysis_message(
                settings.Surface.SetSurfaceNumber(surface_number),
                'FFT PSF',
            )

        data = None
        x = None
        y = None
        image_delta = None

        for field_index, field_number in enumerate(fields):
            for wavelength_index, wavelength_number in enumerate(wavelengths):
                _raise_analysis_message(
                    settings.Field.SetFieldNumber(field_number),
                    'FFT PSF',
                )

                if wavelength_number == 0:
                    _raise_analysis_message(
                        settings.Wavelength.UseAllWavelengths(),
                        'FFT PSF',
                    )
                else:
                    _raise_analysis_message(
                        settings.Wavelength.SetWavelengthNumber(wavelength_number),
                        'FFT PSF',
                    )

                _raise_analysis_message(
                    analysis.ApplyAndWaitForCompletion(),
                    'FFT PSF',
                )

                results = analysis.GetResults()

                if results is None or int(results.NumberOfDataGrids) < 1:
                    raise ValueError('The FFT PSF did not return a data grid.')

                grid = results.GetDataGrid(0)

                if grid is None:
                    raise ValueError('The FFT PSF did not return a data grid.')

                nx = int(grid.Nx)
                ny = int(grid.Ny)

                if nx < 1 or ny < 1:
                    raise ValueError(
                        'The FFT PSF returned an empty data grid. '
                        'The requested image_delta may be outside the valid range for this sampling; '
                        'leave image_delta unset or use a smaller value.'
                    )

                values = _grid_values(grid, nx, ny, 'FFT PSF')
                grid_x, grid_y = _grid_coordinates(grid, nx, ny)
                grid_delta = float(grid.Dx)

                if data is None:
                    data = numpy.empty(
                        (len(fields), len(wavelengths), ny, nx),
                        dtype=float,
                    )
                    x = numpy.empty(
                        (len(fields), len(wavelengths), nx),
                        dtype=float,
                    )
                    y = numpy.empty(
                        (len(fields), len(wavelengths), ny),
                        dtype=float,
                    )
                    image_delta = numpy.empty(
                        (len(fields), len(wavelengths)),
                        dtype=float,
                    )
                elif (nx, ny) != (data.shape[3], data.shape[2]):
                    raise ValueError(
                        'The FFT PSF grid size changed between fields or wavelengths.'
                    )

                # Values is already in image order (rows = Y, columns = X).
                data[field_index, wavelength_index] = values
                x[field_index, wavelength_index] = grid_x
                y[field_index, wavelength_index] = grid_y
                image_delta[field_index, wavelength_index] = grid_delta

        if not numpy.isfinite(data).any():
            raise ValueError('The FFT PSF contains no finite values.')

        settings_values = {
            'image_delta': image_delta,
            'psf_type': numpy.str_(psf_kind),
            'normalize': numpy.bool_(normalize),
            'use_polarization': numpy.bool_(use_polarization),
            'pupil_sampling': numpy.int64(pupil_size),
            'image_sampling': numpy.int64(image_size),
        }

        for filename, file_format in files:
            _write_file(
                filename,
                file_format,
                data,
                fields,
                wavelengths,
                x,
                y,
                settings_values,
                x_label='x (um)',
                y_label='y (um)',
                value_label=psf_kind,
            )

        return {
            'shape': [
                len(fields),
                len(wavelengths),
                int(data.shape[2]),
                int(data.shape[3]),
            ],
        }
    finally:
        _close_analysis(analysis)
