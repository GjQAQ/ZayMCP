"""Wavefront Map analysis window."""

import numpy

from zaymcp.zosapi.analyze.image_quality.export import (
    _boolean,
    _close_analysis,
    _export_paths,
    _grid_coordinates,
    _grid_values,
    _indices,
    _raise_analysis_message,
    _sampling,
    _surface,
    _write_file,
)

#: Values of ``ZOSAPI.Analysis.Settings.Polarizations``.
_POLARIZATIONS: tuple[str, ...] = (
    'None',
    'Ex',
    'Ey',
    'Ez',
)


def _polarization(value: object) -> str:
    if not isinstance(value, str) or value not in _POLARIZATIONS:
        choices = ', '.join(_POLARIZATIONS)
        raise ValueError(f'polarization must be one of: {choices}.')

    return value


def export_wavefront_map(
    system,
    paths: object,
    field: object = 1,
    wavelength: object = 1,
    sampling: object = 64,
    surface: object = None,
    remove_tilt: object = False,
    reference_to_primary: object = False,
    use_exit_pupil: object = False,
    polarization: object = 'None',
) -> dict[str, object]:
    """
    Export the wavefront map.

    :param system: Primary optical system on its owning STA thread.
    :param paths: Output file paths.
    :param field: Field selection.
    :param wavelength: Wavelength selection.
    :param sampling: Sampling grid size.
    :param surface: Surface selection.
    :param remove_tilt: Remove tilt.
    :param reference_to_primary: Reference the primary wavelength.
    :param use_exit_pupil: Use the exit pupil.
    :param polarization: Polarization selection.
    :returns: Export metadata and output paths.
    """

    files = _export_paths(paths)
    fields = _indices('field', field)
    wavelengths = _indices('wavelength', wavelength)
    sample_size = _sampling('sampling', sampling)
    surface_number = _surface(surface)
    remove_tilt = _boolean('remove_tilt', remove_tilt)
    reference_to_primary = _boolean('reference_to_primary', reference_to_primary)
    use_exit_pupil = _boolean('use_exit_pupil', use_exit_pupil)
    polarization_value = _polarization(polarization)

    import ZOSAPI

    analysis = system.Analyses.New_Analysis_SettingsFirst(
        ZOSAPI.Analysis.AnalysisIDM.WavefrontMap
    )

    if analysis is None:
        raise ValueError('The Wavefront Map could not be opened.')

    try:
        raw_settings = analysis.GetSettings()

        if raw_settings is None:
            raise ValueError('The Wavefront Map settings could not be read.')

        settings = ZOSAPI.Analysis.Settings.IAS_WavefrontMap(raw_settings)
        settings.Sampling = getattr(
            ZOSAPI.Analysis.SampleSizes,
            f'S_{sample_size}x{sample_size}',
        )
        settings.Rotation = ZOSAPI.Analysis.Settings.Rotations.Rotate_0
        settings.Polarization = getattr(
            ZOSAPI.Analysis.Settings.Polarizations,
            polarization_value,
        )
        settings.RemoveTilt = remove_tilt
        settings.ReferenceToPrimary = reference_to_primary
        settings.UseExitPupil = use_exit_pupil

        if surface_number is None:
            _raise_analysis_message(settings.Surface.UseImageSurface(), 'Wavefront Map')
        else:
            _raise_analysis_message(
                settings.Surface.SetSurfaceNumber(surface_number),
                'Wavefront Map',
            )

        data = None
        x = None
        y = None
        x_label = 'Pupil X'
        y_label = 'Pupil Y'
        value_label = 'Waves'

        for field_index, field_number in enumerate(fields):
            for wavelength_index, wavelength_number in enumerate(wavelengths):
                _raise_analysis_message(
                    settings.Field.SetFieldNumber(field_number),
                    'Wavefront Map',
                )
                _raise_analysis_message(
                    settings.Wavelength.SetWavelengthNumber(wavelength_number),
                    'Wavefront Map',
                )
                _raise_analysis_message(
                    analysis.ApplyAndWaitForCompletion(),
                    'Wavefront Map',
                )

                results = analysis.GetResults()

                if results is None or int(results.NumberOfDataGrids) < 1:
                    raise ValueError('The Wavefront Map did not return a data grid.')

                grid = results.GetDataGrid(0)

                if grid is None:
                    raise ValueError('The Wavefront Map did not return a data grid.')

                nx = int(grid.Nx)
                ny = int(grid.Ny)

                if nx < 1 or ny < 1:
                    raise ValueError('The Wavefront Map returned an empty data grid.')

                values = _grid_values(grid, nx, ny, 'Wavefront Map')
                grid_x, grid_y = _grid_coordinates(grid, nx, ny)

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
                    x_label = str(grid.XLabel) if grid.XLabel else x_label
                    y_label = str(grid.YLabel) if grid.YLabel else y_label
                    value_label = (
                        str(grid.ValueLabel) if grid.ValueLabel else value_label
                    )
                elif (nx, ny) != (data.shape[3], data.shape[2]):
                    raise ValueError(
                        'The Wavefront Map grid size changed between fields or wavelengths.'
                    )

                # Values is already in image order (rows = Y, columns = X).
                data[field_index, wavelength_index] = values
                x[field_index, wavelength_index] = grid_x
                y[field_index, wavelength_index] = grid_y

        if not numpy.isfinite(data).any():
            raise ValueError('The Wavefront Map contains no finite values.')

        settings_values = {
            'sampling': numpy.int64(sample_size),
            'remove_tilt': numpy.bool_(remove_tilt),
            'reference_to_primary': numpy.bool_(reference_to_primary),
            'use_exit_pupil': numpy.bool_(use_exit_pupil),
            'polarization': numpy.str_(polarization_value),
            'x_label': numpy.str_(x_label),
            'y_label': numpy.str_(y_label),
            'value_label': numpy.str_(value_label),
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
                x_label=x_label or 'x',
                y_label=y_label or 'y',
                value_label=value_label,
                cmap='RdBu_r',
                symmetric=True,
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
