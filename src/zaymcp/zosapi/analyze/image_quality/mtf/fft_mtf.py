"""FFT MTF analysis window."""

import numpy

from zaymcp.zosapi.analyze.image_quality.export import (
    _boolean,
    _close_analysis,
    _export_paths,
    _indices,
    _maximum_frequency,
    _raise_analysis_message,
    _sampling,
    _surface,
    _write_series_file,
)
from zaymcp.zosapi.analyze.image_quality.mtf._series import _series_values

#: Values of ``ZOSAPI.Analysis.Settings.Mtf.MtfTypes``.
_MTF_TYPES: tuple[str, ...] = (
    'Modulation',
    'Real',
    'Imaginary',
    'Phase',
    'SquareWave',
)


def _mtf_type(value: object) -> str:
    if not isinstance(value, str) or value not in _MTF_TYPES:
        choices = ', '.join(_MTF_TYPES)
        raise ValueError(f'mtf_type must be one of: {choices}.')

    return value


def export_fft_mtf(
    system,
    paths: object,
    field: object = 1,
    wavelength: object = 1,
    sampling: object = 64,
    maximum_frequency: object = None,
    show_diffraction_limit: object = False,
    mtf_type: object = 'Modulation',
    use_polarization: object = False,
    surface: object = None,
) -> dict[str, object]:
    """
    Export FFT MTF.

    :param system: Primary optical system on its owning STA thread.
    :param paths: Output file paths.
    :param field: Field selection.
    :param wavelength: Wavelength selection.
    :param sampling: Sampling grid size.
    :param maximum_frequency: Upper frequency limit.
    :param show_diffraction_limit: Include the diffraction limit.
    :param mtf_type: MTF component.
    :param use_polarization: Use polarization.
    :param surface: Surface selection.
    :returns: Export metadata and output paths.
    """

    files = _export_paths(paths)
    fields = _indices('field', field)
    wavelengths = _indices('wavelength', wavelength)
    sample_size = _sampling('sampling', sampling)
    max_frequency = _maximum_frequency(maximum_frequency)
    show_diffraction_limit = _boolean('show_diffraction_limit', show_diffraction_limit)
    mtf_kind = _mtf_type(mtf_type)
    use_polarization = _boolean('use_polarization', use_polarization)
    surface_number = _surface(surface)

    import ZOSAPI

    analysis = system.Analyses.New_Analysis_SettingsFirst(
        ZOSAPI.Analysis.AnalysisIDM.FftMtf
    )

    if analysis is None:
        raise ValueError('The FFT MTF could not be opened.')

    try:
        raw_settings = analysis.GetSettings()

        if raw_settings is None:
            raise ValueError('The FFT MTF settings could not be read.')

        settings = ZOSAPI.Analysis.Settings.Mtf.IAS_FftMtf(raw_settings)
        settings.SampleSize = getattr(
            ZOSAPI.Analysis.SampleSizes,
            f'S_{sample_size}x{sample_size}',
        )
        settings.Type = getattr(
            ZOSAPI.Analysis.Settings.Mtf.MtfTypes,
            mtf_kind,
        )
        settings.ShowDiffractionLimit = show_diffraction_limit
        settings.UsePolarization = use_polarization

        if max_frequency is not None:
            settings.MaximumFrequency = max_frequency

        if surface_number is None:
            _raise_analysis_message(settings.Surface.UseImageSurface(), 'FFT MTF')
        else:
            _raise_analysis_message(
                settings.Surface.SetSurfaceNumber(surface_number),
                'FFT MTF',
            )

        data = None
        frequencies = None
        series_labels = None
        x_label = 'Spatial Frequency'

        for field_index, field_number in enumerate(fields):
            for wavelength_index, wavelength_number in enumerate(wavelengths):
                _raise_analysis_message(
                    settings.Field.SetFieldNumber(field_number),
                    'FFT MTF',
                )
                _raise_analysis_message(
                    settings.Wavelength.SetWavelengthNumber(wavelength_number),
                    'FFT MTF',
                )
                _raise_analysis_message(
                    analysis.ApplyAndWaitForCompletion(),
                    'FFT MTF',
                )

                results = analysis.GetResults()

                if results is None:
                    raise ValueError('The FFT MTF did not return a result.')

                grid_frequencies, values, labels, grid_x_label = _series_values(
                    results, 'FFT MTF'
                )

                if data is None:
                    data = numpy.empty(
                        (
                            len(fields),
                            len(wavelengths),
                            len(grid_frequencies),
                            len(labels),
                        ),
                        dtype=float,
                    )
                    frequencies = numpy.empty(
                        (
                            len(fields),
                            len(wavelengths),
                            len(grid_frequencies),
                        ),
                        dtype=float,
                    )
                    series_labels = labels
                    x_label = grid_x_label
                elif (
                    len(grid_frequencies) != data.shape[2]
                    or len(labels) != data.shape[3]
                ):
                    raise ValueError(
                        'The FFT MTF frequency grid or series changed between '
                        'fields or wavelengths.'
                    )
                elif labels != series_labels:
                    raise ValueError(
                        'The FFT MTF series labels changed between fields or '
                        'wavelengths.'
                    )

                data[field_index, wavelength_index] = values
                frequencies[field_index, wavelength_index] = grid_frequencies

        if not numpy.isfinite(data).any():
            raise ValueError('The FFT MTF contains no finite values.')

        settings_values = {
            'sampling': numpy.int64(sample_size),
            'show_diffraction_limit': numpy.bool_(show_diffraction_limit),
            'maximum_frequency': numpy.float64(
                max_frequency if max_frequency is not None else 0.0
            ),
            'mtf_type': numpy.str_(mtf_kind),
            'use_polarization': numpy.bool_(use_polarization),
        }

        for filename, file_format in files:
            _write_series_file(
                filename,
                file_format,
                data,
                fields,
                wavelengths,
                frequencies,
                series_labels,
                settings_values,
                x_label=x_label,
                y_label=mtf_kind,
            )

        return {
            'shape': [
                len(fields),
                len(wavelengths),
                int(data.shape[2]),
                int(data.shape[3]),
            ],
            'series_labels': series_labels,
        }
    finally:
        _close_analysis(analysis)
