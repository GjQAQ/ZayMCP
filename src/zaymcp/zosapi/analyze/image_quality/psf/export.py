"""Shared PSF export helpers."""

import math
import os

import numpy

from zaymcp.zosapi.model.fields import text

#: Sample grid sizes accepted by the PSF analyses.
_SAMPLE_SIZES: tuple[int, ...] = (
    32,
    64,
    128,
    256,
    512,
    1024,
    2048,
    4096,
    8192,
    16384,
)

#: Output formats keyed by file extension.
_FORMATS: dict[str, str] = {
    '.npz': 'npz',
    '.mat': 'mat',
    '.png': 'png',
}


def _raise_analysis_message(message, action: str) -> None:
    if message is None or str(message.ErrorCode) == 'Success':
        return

    detail = text(message.Text)

    if detail:
        raise ValueError(f'{action} failed. {detail}')

    raise ValueError(f'{action} failed.')


def _export_paths(paths: object) -> list[tuple[str, str]]:
    if not isinstance(paths, list) or not paths:
        raise ValueError('paths must contain at least one file path.')

    files = []
    seen = set()

    for path in paths:
        if not isinstance(path, str):
            raise TypeError('Each path must be a string.')

        filename = path.strip()

        if not filename or not os.path.isabs(filename):
            raise ValueError(f'{path!r} must be a full file path.')

        extension = os.path.splitext(filename)[1].lower()
        file_format = _FORMATS.get(extension)

        if file_format is None:
            raise ValueError(f'{filename!r} must end with .npz, .mat, or .png.')

        directory = os.path.dirname(filename)

        if not os.path.isdir(directory):
            raise ValueError(f'The directory {directory!r} does not exist.')

        key = os.path.normcase(os.path.abspath(filename))

        if key in seen:
            raise ValueError(f'{filename!r} is listed more than once.')

        seen.add(key)
        files.append((filename, file_format))

    return files


def _indices(name: str, value: object) -> list[int]:
    items = value if isinstance(value, list) else [value]

    if not items:
        raise ValueError(f'{name} must contain at least one number.')

    result = []

    for item in items:
        if isinstance(item, bool) or not isinstance(item, int) or item < 1:
            raise ValueError(f'{name} must contain integers of at least 1.')

        result.append(item)

    if len(set(result)) != len(result):
        raise ValueError(f'{name} must not contain duplicates.')

    return result


def _wavelengths(value: object) -> list[int]:
    items = value if isinstance(value, list) else [value]

    if not items:
        raise ValueError('wavelength must contain at least one number.')

    result = []

    for item in items:
        if isinstance(item, bool) or not isinstance(item, int) or item < 0:
            raise ValueError('wavelength must contain integers of at least 0.')

        result.append(item)

    if len(set(result)) != len(result):
        raise ValueError('wavelength must not contain duplicates.')

    if 0 in result and result != [0]:
        raise ValueError('wavelength 0 (all) must be used alone.')

    return result


def _sampling(name: str, value: object) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value not in _SAMPLE_SIZES
    ):
        choices = ', '.join(str(size) for size in _SAMPLE_SIZES)
        raise ValueError(f'{name} must be one of: {choices}.')

    return value


def _image_delta(value: object) -> float | None:
    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError('image_delta must be a number.')

    number = float(value)

    if not math.isfinite(number) or number <= 0:
        raise ValueError('image_delta must be a positive number.')

    return number


def _boolean(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f'{name} must be a boolean.')

    return value


def _grid_values(grid, nx: int, ny: int, action: str) -> numpy.ndarray:
    # IAR_DataGrid.Values is in image order: rows are Y, columns are X.
    values = grid.Values

    if values is None:
        return numpy.array(
            [[float(grid.Z(row, column)) for column in range(nx)] for row in range(ny)],
            dtype=float,
        )

    array = numpy.asarray(values, dtype=float)

    if array.shape != (ny, nx):
        raise ValueError(
            f'The {action} grid has shape {array.shape}, expected {(ny, nx)}.'
        )

    return array


def _grid_coordinates(grid, nx: int, ny: int) -> tuple[numpy.ndarray, numpy.ndarray]:
    x = numpy.array([float(grid.X(row)) for row in range(nx)], dtype=float)
    y = numpy.array([float(grid.Y(column)) for column in range(ny)], dtype=float)

    return x, y


def _write_npz(
    filename: str,
    data: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    x: numpy.ndarray,
    y: numpy.ndarray,
    image_delta: numpy.ndarray,
    psf_type: str,
    normalize: bool,
    use_polarization: bool,
    pupil_sampling: int,
    image_sampling: int,
    *,
    use_centroid: bool | None = None,
) -> None:
    arrays = {
        'data': data,
        'fields': numpy.asarray(fields, dtype=numpy.int64),
        'wavelengths': numpy.asarray(wavelengths, dtype=numpy.int64),
        'x': x,
        'y': y,
        'image_delta': image_delta,
        'psf_type': numpy.str_(psf_type),
        'normalize': numpy.bool_(normalize),
        'use_polarization': numpy.bool_(use_polarization),
        'pupil_sampling': numpy.int64(pupil_sampling),
        'image_sampling': numpy.int64(image_sampling),
    }

    if use_centroid is not None:
        arrays['use_centroid'] = numpy.bool_(use_centroid)

    numpy.savez_compressed(filename, **arrays)


def _write_mat(
    filename: str,
    data: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    x: numpy.ndarray,
    y: numpy.ndarray,
    image_delta: numpy.ndarray,
    psf_type: str,
    normalize: bool,
    use_polarization: bool,
    pupil_sampling: int,
    image_sampling: int,
    *,
    use_centroid: bool | None = None,
) -> None:
    try:
        import scipy.io
    except ImportError as exc:
        raise ValueError('Writing .mat requires scipy.') from exc

    values = {
        'data': data,
        'fields': numpy.asarray(fields, dtype=numpy.int64),
        'wavelengths': numpy.asarray(wavelengths, dtype=numpy.int64),
        'x': x,
        'y': y,
        'image_delta': image_delta,
        'psf_type': psf_type,
        'normalize': bool(normalize),
        'use_polarization': bool(use_polarization),
        'pupil_sampling': numpy.int64(pupil_sampling),
        'image_sampling': numpy.int64(image_sampling),
    }

    if use_centroid is not None:
        values['use_centroid'] = bool(use_centroid)

    scipy.io.savemat(filename, values)


def _write_png(
    filename: str,
    data: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    x: numpy.ndarray,
    y: numpy.ndarray,
    psf_type: str,
) -> None:
    try:
        import matplotlib

        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ValueError('Writing .png requires matplotlib.') from exc

    n_field = len(fields)
    n_wl = len(wavelengths)
    vmin = float(numpy.nanmin(data))
    vmax = float(numpy.nanmax(data))
    x_min = float(numpy.min(x))
    x_max = float(numpy.max(x))
    y_min = float(numpy.min(y))
    y_max = float(numpy.max(y))
    figure, axes = plt.subplots(
        n_field,
        n_wl,
        figsize=(3.2 * n_wl, 3.0 * n_field),
        squeeze=False,
        layout='constrained',
    )
    image = None

    try:
        for field_index in range(n_field):
            for wavelength_index in range(n_wl):
                axis = axes[field_index, wavelength_index]
                grid_x = x[field_index, wavelength_index]
                grid_y = y[field_index, wavelength_index]
                image = axis.imshow(
                    data[field_index, wavelength_index],
                    origin='lower',
                    extent=[
                        float(grid_x[0]),
                        float(grid_x[-1]),
                        float(grid_y[0]),
                        float(grid_y[-1]),
                    ],
                    cmap='inferno',
                    vmin=vmin,
                    vmax=vmax,
                    aspect='equal',
                    interpolation='nearest',
                )
                axis.set_xlim(x_min, x_max)
                axis.set_ylim(y_min, y_max)

                if field_index == 0:
                    label = (
                        'all'
                        if wavelengths[wavelength_index] == 0
                        else str(wavelengths[wavelength_index])
                    )
                    axis.set_title(f'wavelength {label}', fontsize=10)

                if wavelength_index == 0:
                    axis.set_ylabel(f'field {fields[field_index]}\ny (um)', fontsize=9)

                if field_index == n_field - 1:
                    axis.set_xlabel('x (um)', fontsize=9)

                if field_index != n_field - 1:
                    axis.set_xticks([])

                if wavelength_index != 0:
                    axis.set_yticks([])

                axis.tick_params(labelsize=8)

        figure.colorbar(
            image,
            ax=axes.ravel().tolist(),
            shrink=0.9,
            label=psf_type,
        )
        figure.savefig(filename, dpi=150)
    finally:
        plt.close(figure)


def _write_file(
    filename: str,
    file_format: str,
    data: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    x: numpy.ndarray,
    y: numpy.ndarray,
    image_delta: numpy.ndarray,
    psf_type: str,
    normalize: bool,
    use_polarization: bool,
    pupil_sampling: int,
    image_sampling: int,
    *,
    use_centroid: bool | None = None,
) -> None:
    if file_format == 'npz':
        _write_npz(
            filename,
            data,
            fields,
            wavelengths,
            x,
            y,
            image_delta,
            psf_type,
            normalize,
            use_polarization,
            pupil_sampling,
            image_sampling,
            use_centroid=use_centroid,
        )

        return

    if file_format == 'mat':
        _write_mat(
            filename,
            data,
            fields,
            wavelengths,
            x,
            y,
            image_delta,
            psf_type,
            normalize,
            use_polarization,
            pupil_sampling,
            image_sampling,
            use_centroid=use_centroid,
        )

        return

    _write_png(filename, data, fields, wavelengths, x, y, psf_type)


def _close_analysis(analysis) -> None:
    # The data is already copied. Closing the window should not replace that result.
    try:
        analysis.Close()
    except Exception:  # noqa: BLE001
        return
