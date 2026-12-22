"""Matrix Spot Diagram analysis window."""

import math
import random

import numpy

from zaymcp.zosapi.analyze.image_quality.export import (
    _boolean,
    _export_paths,
    _selection,
    _surface,
)
from zaymcp.zosapi.analyze.image_quality.rays_and_spots._spot_export import (
    _write_spot_file,
)

#: Values of ``ZOSAPI.Analysis.Settings.Spot.Patterns``.
_PATTERNS: tuple[str, ...] = (
    'Square',
    'Hexapolar',
    'Dithered',
)

#: Values of ``ZOSAPI.Analysis.Settings.Spot.Reference``.
_REFERENCES: tuple[str, ...] = (
    'ChiefRay',
    'Centroid',
    'Middle',
    'Vertex',
)

#: Lens units converted to micrometers.
_UNIT_FACTORS: dict[str, float] = {
    'Millimeters': 1000.0,
    'Centimeters': 10000.0,
    'Inches': 25400.0,
    'Meters': 1000000.0,
}


def _pattern(value: object) -> str:
    if not isinstance(value, str) or value not in _PATTERNS:
        choices = ', '.join(_PATTERNS)
        raise ValueError(f'pattern must be one of: {choices}.')

    return value


def _reference(value: object) -> str:
    if not isinstance(value, str) or value not in _REFERENCES:
        choices = ', '.join(_REFERENCES)
        raise ValueError(f'refer_to must be one of: {choices}.')

    return value


def _ray_density(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 64:
        raise ValueError('ray_density must be an integer from 1 to 64.')

    return value


def _pattern_points(pattern: str, density: int) -> list[tuple[float, float]]:
    if pattern == 'Hexapolar':
        points = [(0.0, 0.0)]

        for ring in range(1, density + 1):
            radius = ring / density
            count = 6 * ring

            for index in range(count):
                angle = 2 * math.pi * index / count
                points.append((radius * math.cos(angle), radius * math.sin(angle)))

        return points

    if pattern == 'Square':
        return [
            (x / density, y / density)
            for x in range(-density, density + 1)
            for y in range(-density, density + 1)
        ]

    generator = random.Random(0)
    count = (2 * density + 1) ** 2
    points = []

    while len(points) < count:
        x = generator.uniform(-1.0, 1.0)
        y = generator.uniform(-1.0, 1.0)

        if x * x + y * y <= 1.0:
            points.append((x, y))

    return points


def _normalized_field(fields, field_number: int) -> tuple[float, float]:
    field = fields.GetField(field_number)
    x = float(field.X)
    y = float(field.Y)
    normalization = str(fields.Normalization)

    if normalization == 'Radial':
        max_radial = 0.0

        for index in range(1, int(fields.NumberOfFields) + 1):
            item = fields.GetField(index)
            max_radial = max(max_radial, math.hypot(float(item.X), float(item.Y)))

        if max_radial == 0:
            return 0.0, 0.0

        return x / max_radial, y / max_radial

    max_x = 0.0
    max_y = 0.0

    for index in range(1, int(fields.NumberOfFields) + 1):
        item = fields.GetField(index)
        max_x = max(max_x, abs(float(item.X)))
        max_y = max(max_y, abs(float(item.Y)))

    return (
        x / max_x if max_x else 0.0,
        y / max_y if max_y else 0.0,
    )


def _reference_point(
    x: numpy.ndarray,
    y: numpy.ndarray,
    reference: str,
    chief: tuple[float, float] | None,
) -> tuple[float, float]:
    valid = numpy.isfinite(x) & numpy.isfinite(y)

    if not valid.any():
        return math.nan, math.nan

    values_x = x[valid]
    values_y = y[valid]

    if reference == 'Centroid':
        return float(values_x.mean()), float(values_y.mean())

    if reference == 'Middle':
        return (
            float((values_x.min() + values_x.max()) / 2),
            float((values_y.min() + values_y.max()) / 2),
        )

    if reference == 'Vertex':
        return 0.0, 0.0

    if chief is None:
        return float(values_x.mean()), float(values_y.mean())

    return chief


def export_matrix_spot(
    system,
    paths: object,
    field: object = None,
    wavelength: object = None,
    ray_density: object = 6,
    pattern: object = 'Hexapolar',
    refer_to: object = 'ChiefRay',
    ignore_lateral_color: object = False,
    surface: object = None,
) -> dict[str, object]:
    """
    Export the matrix spot diagram.

    :param system: Primary optical system on its owning STA thread.
    :param paths: Output file paths.
    :param field: Field selection.
    :param wavelength: Wavelength selection.
    :param ray_density: Ray density.
    :param pattern: Ray pattern.
    :param refer_to: Spot reference.
    :param ignore_lateral_color: Ignore lateral color.
    :param surface: Surface selection.
    :returns: Export metadata and output paths.
    """

    files = _export_paths(paths)
    density = _ray_density(ray_density)
    pattern_kind = _pattern(pattern)
    reference_kind = _reference(refer_to)
    ignore_lateral_color = _boolean('ignore_lateral_color', ignore_lateral_color)
    surface_number = _surface(surface)

    field_data = system.SystemData.Fields
    wavelength_data = system.SystemData.Wavelengths
    num_fields = int(field_data.NumberOfFields)
    num_wavelengths = int(wavelength_data.NumberOfWavelengths)
    fields = _selection('field', field, num_fields)
    wavelengths = _selection('wavelength', wavelength, num_wavelengths)

    if any(number > num_fields for number in fields):
        raise ValueError(f'field must be from 1 to {num_fields}.')

    if any(number > num_wavelengths for number in wavelengths):
        raise ValueError(f'wavelength must be from 1 to {num_wavelengths}.')

    if surface_number is None:
        surface_number = int(system.LDE.NumberOfSurfaces) - 1

    units = str(system.SystemData.Units.LensUnits)
    factor = _UNIT_FACTORS.get(units)

    if factor is None:
        raise ValueError(f'The lens units {units} are not supported.')

    primary_index = 0

    for index in range(1, num_wavelengths + 1):
        if bool(wavelength_data.GetWavelength(index).IsPrimary):
            if index in wavelengths:
                primary_index = wavelengths.index(index)

            break

    points = _pattern_points(pattern_kind, density)
    pupil_x = numpy.array([point[0] for point in points], dtype=float)
    pupil_y = numpy.array([point[1] for point in points], dtype=float)

    import ZOSAPI
    from System import Double, Int32

    ray_type = ZOSAPI.Tools.RayTrace.RaysType.Real
    n_field = len(fields)
    n_wavelength = len(wavelengths)
    n_ray = len(points)
    rays_x = numpy.full((n_field, n_wavelength, n_ray), numpy.nan, dtype=float)
    rays_y = numpy.full((n_field, n_wavelength, n_ray), numpy.nan, dtype=float)
    rms_radius = numpy.empty((n_field, n_wavelength), dtype=float)
    geo_radius = numpy.empty((n_field, n_wavelength), dtype=float)
    reference_x = numpy.empty((n_field, n_wavelength), dtype=float)
    reference_y = numpy.empty((n_field, n_wavelength), dtype=float)

    batch = system.Tools.OpenBatchRayTrace()

    if batch is None:
        raise ValueError('The Matrix Spot batch ray trace could not be opened.')

    def trace(hx: float, hy: float, wavelength_number: int, px: float, py: float):
        error = Int32(0)
        vignette = Int32(0)
        x = Double(0.0)
        y = Double(0.0)
        z = Double(0.0)
        l = Double(0.0)
        m = Double(0.0)
        n = Double(0.0)
        l2 = Double(0.0)
        m2 = Double(0.0)
        n2 = Double(0.0)
        opd = Double(0.0)
        intensity = Double(0.0)

        return batch.SingleRayNormUnpol(
            ray_type,
            surface_number,
            wavelength_number,
            hx,
            hy,
            px,
            py,
            False,
            error,
            vignette,
            x,
            y,
            z,
            l,
            m,
            n,
            l2,
            m2,
            n2,
            opd,
            intensity,
        )

    try:
        for field_index, field_number in enumerate(fields):
            hx, hy = _normalized_field(field_data, field_number)
            raw_x = numpy.full((n_wavelength, n_ray), numpy.nan, dtype=float)
            raw_y = numpy.full((n_wavelength, n_ray), numpy.nan, dtype=float)
            references = numpy.empty((n_wavelength, 2), dtype=float)

            for wavelength_index, wavelength_number in enumerate(wavelengths):
                for ray_index, (px, py) in enumerate(points):
                    output = trace(hx, hy, wavelength_number, px, py)

                    if output[0] and int(output[1]) == 0 and int(output[2]) == 0:
                        raw_x[wavelength_index, ray_index] = float(output[3])
                        raw_y[wavelength_index, ray_index] = float(output[4])

                chief_output = trace(hx, hy, wavelength_number, 0.0, 0.0)
                chief = None

                if (
                    chief_output[0]
                    and int(chief_output[1]) == 0
                    and int(chief_output[2]) == 0
                ):
                    chief = (float(chief_output[3]), float(chief_output[4]))

                references[wavelength_index] = _reference_point(
                    raw_x[wavelength_index],
                    raw_y[wavelength_index],
                    reference_kind,
                    chief,
                )

            for wavelength_index in range(n_wavelength):
                if ignore_lateral_color:
                    used_x, used_y = references[wavelength_index]
                else:
                    used_x, used_y = references[primary_index]

                reference_x[field_index, wavelength_index] = used_x * factor
                reference_y[field_index, wavelength_index] = used_y * factor
                x = (raw_x[wavelength_index] - used_x) * factor
                y = (raw_y[wavelength_index] - used_y) * factor
                rays_x[field_index, wavelength_index] = x
                rays_y[field_index, wavelength_index] = y
                valid = numpy.isfinite(x) & numpy.isfinite(y)

                if not valid.any():
                    rms_radius[field_index, wavelength_index] = math.nan
                    geo_radius[field_index, wavelength_index] = math.nan
                    continue

                radius = numpy.hypot(x[valid], y[valid])
                rms_radius[field_index, wavelength_index] = float(
                    numpy.sqrt(numpy.mean(radius * radius))
                )
                geo_radius[field_index, wavelength_index] = float(radius.max())
    finally:
        batch.Close()

    if not numpy.isfinite(rays_x).any():
        raise ValueError('The Matrix Spot contains no valid rays.')

    settings_values = {
        'ray_density': numpy.int64(density),
        'pattern': numpy.str_(pattern_kind),
        'refer_to': numpy.str_(reference_kind),
        'ignore_lateral_color': numpy.bool_(ignore_lateral_color),
        'lens_units': numpy.str_(units),
    }

    for filename, file_format in files:
        _write_spot_file(
            filename,
            file_format,
            rays_x,
            rays_y,
            pupil_x,
            pupil_y,
            fields,
            wavelengths,
            rms_radius,
            geo_radius,
            reference_x,
            reference_y,
            settings_values,
        )

    return {
        'shape': [n_field, n_wavelength, n_ray],
        'fields': fields,
        'wavelengths': wavelengths,
    }
