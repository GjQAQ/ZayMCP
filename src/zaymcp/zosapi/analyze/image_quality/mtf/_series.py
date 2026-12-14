"""Shared MTF data-series extraction."""

import numpy


def _vector_values(data, length: int, action: str) -> numpy.ndarray:
    values = data.Data

    if values is None:
        return numpy.array(
            [float(data.GetValueAt(index)) for index in range(length)],
            dtype=float,
        )

    array = numpy.asarray(values, dtype=float)

    if array.shape != (length,):
        raise ValueError(
            f'The {action} frequency grid has shape {array.shape}, '
            f'expected {(length,)}.'
        )

    return array


def _matrix_values(data, rows: int, cols: int, action: str) -> numpy.ndarray:
    values = data.Data

    if values is None:
        return numpy.array(
            [
                [float(data.GetValueAt(row, column)) for column in range(cols)]
                for row in range(rows)
            ],
            dtype=float,
        )

    array = numpy.asarray(values, dtype=float)

    if array.shape != (rows, cols):
        raise ValueError(
            f'The {action} data has shape {array.shape}, expected {(rows, cols)}.'
        )

    return array


def _series_values(
    results, action: str
) -> tuple[numpy.ndarray, numpy.ndarray, list[str], str]:
    count = int(results.NumberOfDataSeries)

    if count < 1:
        raise ValueError(f'The {action} did not return a data series.')

    frequencies = None
    columns = []
    labels = []
    x_label = 'Spatial Frequency'

    for index in range(count):
        series = results.GetDataSeries(index)

        if series is None:
            raise ValueError(f'The {action} did not return a data series.')

        x_data = series.XData
        y_data = series.YData

        if x_data is None or y_data is None:
            raise ValueError(f'The {action} did not return a data series.')

        length = int(x_data.Length)
        rows = int(y_data.Rows)
        cols = int(y_data.Cols)

        if length < 1 or rows < 1 or cols < 1:
            raise ValueError(f'The {action} returned an empty data series.')

        if rows != length:
            raise ValueError(
                f'The {action} data has {rows} rows but {length} frequencies.'
            )

        series_frequencies = _vector_values(x_data, length, action)

        if frequencies is None:
            frequencies = series_frequencies
            x_label = str(series.XLabel) if series.XLabel else x_label
        elif not numpy.allclose(frequencies, series_frequencies):
            raise ValueError(
                f'The {action} frequency grid changed between data series.'
            )

        values = _matrix_values(y_data, rows, cols, action)
        series_labels = [str(label) for label in series.SeriesLabels]

        if len(series_labels) != cols:
            raise ValueError(
                f'The {action} returned {len(series_labels)} labels for {cols} columns.'
            )

        description = str(series.Description)
        prefix = 'Diffraction limit ' if 'Diffraction limit' in description else ''

        for column in range(cols):
            columns.append(values[:, column])
            labels.append(f'{prefix}{series_labels[column]}')

    return frequencies, numpy.column_stack(columns), labels, x_label
