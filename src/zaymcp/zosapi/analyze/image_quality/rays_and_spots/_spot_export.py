"""Shared Matrix Spot output."""

import numpy

from zaymcp.zosapi.analyze.image_quality.export import _write_mat, _write_npz


def _write_spot_png(
    filename: str,
    rays_x: numpy.ndarray,
    rays_y: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    rms_radius: numpy.ndarray,
    geo_radius: numpy.ndarray,
) -> None:
    try:
        import matplotlib

        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ValueError('Writing .png requires matplotlib.') from exc

    n_field = len(fields)
    n_wl = len(wavelengths)
    figure, axes = plt.subplots(
        n_field,
        n_wl,
        figsize=(3.2 * n_wl, 3.0 * n_field),
        squeeze=False,
        layout='constrained',
    )

    try:
        for field_index in range(n_field):
            for wavelength_index in range(n_wl):
                axis = axes[field_index, wavelength_index]
                x = rays_x[field_index, wavelength_index]
                y = rays_y[field_index, wavelength_index]
                finite = numpy.isfinite(x) & numpy.isfinite(y)

                axis.plot(x[finite], y[finite], '.', markersize=1.5, color='black')

                limit = 0.0

                if finite.any():
                    limit = float(
                        numpy.nanmax(numpy.maximum(numpy.abs(x), numpy.abs(y)))
                    )

                geo = float(geo_radius[field_index, wavelength_index])

                if numpy.isfinite(geo):
                    limit = max(limit, geo)

                if limit <= 0:
                    limit = 1.0

                limit *= 1.1
                axis.set_xlim(-limit, limit)
                axis.set_ylim(-limit, limit)
                axis.set_aspect('equal')
                axis.text(
                    0.02,
                    0.98,
                    f'RMS {float(rms_radius[field_index, wavelength_index]):.2f} um',
                    transform=axis.transAxes,
                    verticalalignment='top',
                    fontsize=7,
                )

                if field_index == 0:
                    axis.set_title(
                        f'wavelength {wavelengths[wavelength_index]}', fontsize=10
                    )

                if wavelength_index == 0:
                    axis.set_ylabel(f'field {fields[field_index]}\nY (um)', fontsize=9)

                if field_index == n_field - 1:
                    axis.set_xlabel('X (um)', fontsize=9)

                if field_index != n_field - 1:
                    axis.set_xticks([])

                if wavelength_index != 0:
                    axis.set_yticks([])

                axis.tick_params(labelsize=8)

        figure.savefig(filename, dpi=150)
    finally:
        plt.close(figure)


def _write_spot_file(
    filename: str,
    file_format: str,
    rays_x: numpy.ndarray,
    rays_y: numpy.ndarray,
    pupil_x: numpy.ndarray,
    pupil_y: numpy.ndarray,
    fields: list[int],
    wavelengths: list[int],
    rms_radius: numpy.ndarray,
    geo_radius: numpy.ndarray,
    reference_x: numpy.ndarray,
    reference_y: numpy.ndarray,
    settings: dict[str, object],
) -> None:
    arrays = {
        'rays_x': rays_x,
        'rays_y': rays_y,
        'pupil_x': pupil_x,
        'pupil_y': pupil_y,
        'fields': numpy.asarray(fields, dtype=numpy.int64),
        'wavelengths': numpy.asarray(wavelengths, dtype=numpy.int64),
        'rms_radius': rms_radius,
        'geo_radius': geo_radius,
        'reference_x': reference_x,
        'reference_y': reference_y,
        'units': numpy.str_('um'),
        **settings,
    }

    if file_format == 'npz':
        _write_npz(filename, arrays)

        return

    if file_format == 'mat':
        _write_mat(filename, arrays)

        return

    _write_spot_png(
        filename,
        rays_x,
        rays_y,
        fields,
        wavelengths,
        rms_radius,
        geo_radius,
    )
