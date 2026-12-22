"""Huygens MTF analysis window."""

import numpy

from zaymcp.zosapi.analyze.image_quality.export import (
    _boolean,
    _close_analysis,
    _export_paths,
    _indices,
    _maximum_frequency,
    _nonnegative_float,
    _raise_analysis_message,
    _sampling,
    _write_series_file,
)
from zaymcp.zosapi.analyze.image_quality.mtf._series import _series_values


def export_huygens_mtf(
    system,
    paths: object,
    field: object = 1,
    wavelength: object = 1,
    pupil_sampling: object = 64,
    image_sampling: object = 256,
    image_delta: object = None,
    maximum_frequency: object = None,
    use_polarization: object = False,
) -> dict[str, object]:
    """
    Export Huygens MTF.

    :param system: Primary optical system on its owning STA thread.
    :param paths: Output file paths.
    :param field: Field selection.
    :param wavelength: Wavelength selection.
    :param pupil_sampling: Pupil grid size.
    :param image_sampling: Image grid size.
    :param image_delta: Image sample spacing.
    :param maximum_frequency: Upper frequency limit.
    :param use_polarization: Use polarization.
    :returns: Export metadata and output paths.
    """

    files = _export_paths(paths)
    fields = _indices('field', field)
    wavelengths = _indices('wavelength', wavelength)
    pupil_size = _sampling('pupil_sampling', pupil_sampling)
    image_size = _sampling('image_sampling', image_sampling)
    delta = _nonnegative_float('image_delta', image_delta)
    max_frequency = _maximum_frequency(maximum_frequency)
    use_polarization = _boolean('use_polarization', use_polarization)

    import ZOSAPI

    analysis = system.Analyses.New_Analysis_SettingsFirst(
        ZOSAPI.Analysis.AnalysisIDM.HuygensMtf
    )

    if analysis is None:
        raise ValueError('The Huygens MTF could not be opened.')

    try:
        raw_settings = analysis.GetSettings()

        if raw_settings is None:
            raise ValueError('The Huygens MTF settings could not be read.')

        settings = ZOSAPI.Analysis.Settings.Mtf.IAS_HuygensMtf(raw_settings)
        settings.PupilSampleSize = getattr(
            ZOSAPI.Analysis.SampleSizes,
            f'S_{pupil_size}x{pupil_size}',
        )
        settings.ImageSampleSize = getattr(
            ZOSAPI.Analysis.SampleSizes,
            f'S_{image_size}x{image_size}',
        )
        settings.Type = ZOSAPI.Analysis.Settings.Mtf.HuygensMtfTypes.Modulation
        settings.UsePolarization = use_polarization

        if delta is not None:
            settings.ImageDelta = delta

        if max_frequency is not None:
            settings.MaximumFrequency = max_frequency

        data = None
        frequencies = None
        series_labels = None
        x_label = 'Spatial Frequency'

        for field_index, field_number in enumerate(fields):
            for wavelength_index, wavelength_number in enumerate(wavelengths):
                _raise_analysis_message(
                    settings.Field.SetFieldNumber(field_number),
                    'Huygens MTF',
                )
                _raise_analysis_message(
                    settings.Wavelength.SetWavelengthNumber(wavelength_number),
                    'Huygens MTF',
                )
                _raise_analysis_message(
                    analysis.ApplyAndWaitForCompletion(),
                    'Huygens MTF',
                )

                results = analysis.GetResults()

                if results is None:
                    raise ValueError('The Huygens MTF did not return a result.')

                grid_frequencies, values, labels, grid_x_label = _series_values(
                    results, 'Huygens MTF'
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
                        'The Huygens MTF frequency grid or series changed between '
                        'fields or wavelengths.'
                    )
                elif labels != series_labels:
                    raise ValueError(
                        'The Huygens MTF series labels changed between fields or '
                        'wavelengths.'
                    )

                data[field_index, wavelength_index] = values
                frequencies[field_index, wavelength_index] = grid_frequencies

        if not numpy.isfinite(data).any():
            raise ValueError('The Huygens MTF contains no finite values.')

        settings_values = {
            'pupil_sampling': numpy.int64(pupil_size),
            'image_sampling': numpy.int64(image_size),
            'image_delta': numpy.float64(delta if delta is not None else 0.0),
            'maximum_frequency': numpy.float64(
                max_frequency if max_frequency is not None else 0.0
            ),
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
                y_label='Modulation',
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
