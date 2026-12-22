"""Analysis operations on the connected optical system."""

from zaymcp.zosapi._dispatch import SystemCall
from zaymcp.zosapi.analyze.image_quality.mtf.fft_mtf import export_fft_mtf
from zaymcp.zosapi.analyze.image_quality.mtf.huygens_mtf import export_huygens_mtf
from zaymcp.zosapi.analyze.image_quality.psf.fft_psf import export_fft_psf
from zaymcp.zosapi.analyze.image_quality.psf.huygens_psf import export_huygens_psf
from zaymcp.zosapi.analyze.image_quality.rays_and_spots.matrix_spot import (
    export_matrix_spot,
)
from zaymcp.zosapi.analyze.image_quality.rays_and_spots.single_ray_trace import (
    single_ray_trace,
)
from zaymcp.zosapi.analyze.image_quality.wavefront.wavefront_map import (
    export_wavefront_map,
)
from zaymcp.zosapi.analyze.others import read_first_order


class AnalysisOperations:
    """
    Run analysis operations on the session's STA thread.

    :param call: Dispatch an operation with the primary optical system.
    """

    def __init__(self, call: SystemCall):
        self._call = call

    def single_ray_trace(
        self,
        wavelength: int = 1,
        hx: float = 0,
        hy: float = 0,
        px: float = 0,
        py: float = 0,
        trace_type: str = 'DirectionCosines',
    ) -> dict[str, object]:
        """
        Return the Single Ray Trace table for one ray.

        ``hx`` and ``hy`` are the normalized field coordinates. ``px`` and ``py`` are the normalized pupil coordinates. ``trace_type`` selects the table shown in that window.

        :param int wavelength: 1-based wavelength number.
        :param float hx: Normalized field coordinate X.
        :param float hy: Normalized field coordinate Y.
        :param float px: Normalized pupil coordinate X.
        :param float py: Normalized pupil coordinate Y.
        :param str trace_type: ``DirectionCosines``, ``TangentAngle``, or ``YmUmYcUc``.
        :returns: The ray settings and one row per surface. ``columns`` are the table headings. ``values`` follow those headings. A missing number, such as an infinite object thickness, is ``None``. ``message`` is empty when the table has no error line.
        :rtype: dict[str, object]
        :raises ValueError: The ray settings or the table cannot be used.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def trace(system):
            return single_ray_trace(system, wavelength, hx, hy, px, py, trace_type)

        return self._call(trace)

    def export_matrix_spot(
        self,
        paths: list[str],
        field: int | list[int] | None = None,
        wavelength: int | list[int] | None = None,
        ray_density: int = 6,
        pattern: str = 'Hexapolar',
        refer_to: str = 'ChiefRay',
        ignore_lateral_color: bool = False,
        surface: int | None = None,
    ) -> dict[str, object]:
        """
        Export a Matrix Spot Diagram for the selected fields and wavelengths.

        ``field`` and ``wavelength`` are 1-based. ``None`` selects every field or wavelength. The data shape is ``(len(field), len(wavelength), ray)``. Ray coordinates are in micrometers; a ray that does not reach the surface is ``NaN``. ``.npz`` and ``.mat`` store the ray coordinates, pupil pattern, spot radii, reference points, and settings. ``.png`` draws one spot diagram per field and wavelength, with fields as rows and wavelengths as columns.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] | None field: 1-based field number, a list of them, or ``None`` for every field.
        :param int | list[int] | None wavelength: 1-based wavelength number, a list of them, or ``None`` for every wavelength.
        :param int ray_density: Number of rings or points in the pupil pattern. An integer from 1 to 64.
        :param str pattern: ``Square``, ``Hexapolar``, or ``Dithered``.
        :param str refer_to: ``ChiefRay``, ``Centroid``, ``Middle``, or ``Vertex``.
        :param bool ignore_lateral_color: Reference each field and wavelength independently.
        :param int | None surface: Surface number, or ``None`` for the image surface.
        :returns: The data shape and the exported field and wavelength numbers.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, density, pattern, reference, surface, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_matrix_spot(
                system,
                paths,
                field,
                wavelength,
                ray_density,
                pattern,
                refer_to,
                ignore_lateral_color,
                surface,
            )
        )

    def export_huygens_psf(
        self,
        paths: list[str],
        field: int | list[int] = 1,
        wavelength: int | list[int] = 1,
        pupil_sampling: int = 64,
        image_sampling: int = 256,
        image_delta: float | None = None,
        psf_type: str = 'Linear',
        normalize: bool = True,
        use_polarization: bool = False,
        use_centroid: bool = False,
    ) -> dict[str, object]:
        """
        Export a Huygens PSF for one or more fields and wavelengths.

        ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given. ``wavelength=0`` combines all active wavelengths and must be used alone; ``wavelengths`` is then ``[0]``. The data shape is ``(len(field), len(wavelength), Ny, Nx)``. ``.npz`` and ``.mat`` store the data, coordinates, spacing, and settings. ``x`` and ``y`` have shape ``(len(field), len(wavelength), Nx)`` and ``(len(field), len(wavelength), Ny)``. ``image_delta`` has shape ``(len(field), len(wavelength))`` because OpticStudio chooses a spacing for each wavelength. ``.png`` draws one subplot per combination, with fields as rows and wavelengths as columns.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] field: 1-based field number, or a list of them.
        :param int | list[int] wavelength: 1-based wavelength number, or a list of them. 0 uses all active wavelengths and must be used alone.
        :param int pupil_sampling: Pupil sampling grid size.
        :param int image_sampling: Image sampling grid size. This sets ``Ny`` and ``Nx``.
        :param float | None image_delta: Image sampling spacing in micrometers. ``None`` keeps the value already in the analysis, which may differ by wavelength.
        :param str psf_type: ``Linear``, ``Log_Minus_1`` through ``Log_Minus_5``, ``Real``, ``Imaginary``, or ``Phase``.
        :param bool normalize: Normalize the PSF to its peak.
        :param bool use_polarization: Include polarization in the calculation.
        :param bool use_centroid: Center the PSF on its centroid before sampling.
        :returns: The data shape.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, sampling, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_huygens_psf(
                system,
                paths,
                field,
                wavelength,
                pupil_sampling,
                image_sampling,
                image_delta,
                psf_type,
                normalize,
                use_polarization,
                use_centroid,
            )
        )

    def export_fft_psf(
        self,
        paths: list[str],
        field: int | list[int] = 1,
        wavelength: int | list[int] = 1,
        pupil_sampling: int = 64,
        image_sampling: int = 256,
        image_delta: float | None = None,
        psf_type: str = 'Linear',
        normalize: bool = True,
        use_polarization: bool = False,
        surface: int | None = None,
    ) -> dict[str, object]:
        """
        Export an FFT PSF for one or more fields and wavelengths.

        ``pupil_sampling`` sets ``SampleSize`` and ``image_sampling`` sets ``OutputSize``. OpticStudio caps the output grid at twice the pupil sampling, so the returned ``shape`` may be smaller than ``image_sampling``. ``field`` and ``wavelength`` are 1-based; ``wavelength=0`` combines all active wavelengths and must be used alone. ``surface`` is ``None`` for the image surface, or a surface number. The data layout matches :meth:`export_huygens_psf`, but ``.npz`` and ``.mat`` do not include ``use_centroid``.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] field: 1-based field number, or a list of them.
        :param int | list[int] wavelength: 1-based wavelength number, or a list of them. 0 uses all active wavelengths and must be used alone.
        :param int pupil_sampling: Pupil sampling grid size.
        :param int image_sampling: Output grid size. The actual grid is capped at twice ``pupil_sampling``.
        :param float | None image_delta: Image sampling spacing in micrometers. ``None`` keeps the value already in the analysis, which may differ by wavelength.
        :param str psf_type: ``Linear``, ``Log``, ``Phase``, ``Real``, or ``Imaginary``.
        :param bool normalize: Normalize the PSF to its peak.
        :param bool use_polarization: Include polarization in the calculation.
        :param int | None surface: Surface number, or ``None`` for the image surface.
        :returns: The data shape.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, sampling, surface, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_fft_psf(
                system,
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
            )
        )

    def export_fft_mtf(
        self,
        paths: list[str],
        field: int | list[int] = 1,
        wavelength: int | list[int] = 1,
        sampling: int = 64,
        maximum_frequency: float | None = None,
        show_diffraction_limit: bool = False,
        mtf_type: str = 'Modulation',
        use_polarization: bool = False,
        surface: int | None = None,
    ) -> dict[str, object]:
        """
        Export an FFT MTF for one or more fields and wavelengths.

        ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given. The data shape is ``(len(field), len(wavelength), frequency, series)``. ``.npz`` and ``.mat`` store the data, frequencies, series labels, and settings. ``frequencies`` has shape ``(len(field), len(wavelength), frequency)``. ``series_labels`` names the columns of ``data``. ``.png`` draws one subplot per combination, with fields as rows and wavelengths as columns.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] field: 1-based field number, or a list of them.
        :param int | list[int] wavelength: 1-based wavelength number, or a list of them.
        :param int sampling: Pupil sampling grid size.
        :param float | None maximum_frequency: Positive maximum frequency in MTF units. ``None`` leaves the analysis default, which is automatic.
        :param bool show_diffraction_limit: Include the diffraction-limit curves.
        :param str mtf_type: ``Modulation``, ``Real``, ``Imaginary``, ``Phase``, or ``SquareWave``.
        :param bool use_polarization: Include polarization in the calculation.
        :param int | None surface: Surface number, or ``None`` for the image surface.
        :returns: The data shape and the series labels.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, sampling, frequency, surface, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_fft_mtf(
                system,
                paths,
                field,
                wavelength,
                sampling,
                maximum_frequency,
                show_diffraction_limit,
                mtf_type,
                use_polarization,
                surface,
            )
        )

    def export_huygens_mtf(
        self,
        paths: list[str],
        field: int | list[int] = 1,
        wavelength: int | list[int] = 1,
        pupil_sampling: int = 64,
        image_sampling: int = 256,
        image_delta: float | None = None,
        maximum_frequency: float | None = None,
        use_polarization: bool = False,
    ) -> dict[str, object]:
        """
        Export a Huygens MTF for one or more fields and wavelengths.

        ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given. The data shape is ``(len(field), len(wavelength), frequency, series)``. ``.npz`` and ``.mat`` store the data, frequencies, series labels, and settings. ``frequencies`` has shape ``(len(field), len(wavelength), frequency)``. ``series_labels`` names the columns of ``data``. ``.png`` draws one subplot per combination, with fields as rows and wavelengths as columns.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] field: 1-based field number, or a list of them.
        :param int | list[int] wavelength: 1-based wavelength number, or a list of them.
        :param int pupil_sampling: Pupil sampling grid size.
        :param int image_sampling: Image sampling grid size.
        :param float | None image_delta: Image sampling spacing in micrometers. ``None`` leaves the analysis default; ``0`` also selects the default spacing.
        :param float | None maximum_frequency: Positive maximum frequency in MTF units. ``None`` leaves the analysis default, which is automatic.
        :param bool use_polarization: Include polarization in the calculation.
        :returns: The data shape and the series labels.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, sampling, image spacing, frequency, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_huygens_mtf(
                system,
                paths,
                field,
                wavelength,
                pupil_sampling,
                image_sampling,
                image_delta,
                maximum_frequency,
                use_polarization,
            )
        )

    def export_wavefront_map(
        self,
        paths: list[str],
        field: int | list[int] = 1,
        wavelength: int | list[int] = 1,
        sampling: int = 64,
        surface: int | None = None,
        remove_tilt: bool = False,
        reference_to_primary: bool = False,
        use_exit_pupil: bool = False,
        polarization: str = 'None',
    ) -> dict[str, object]:
        """
        Export a Wavefront Map for one or more fields and wavelengths.

        ``field`` and ``wavelength`` are 1-based. A list saves every combination, in the order given. The data shape is ``(len(field), len(wavelength), Ny, Nx)``. Values are in waves. ``.npz`` and ``.mat`` store the data, coordinates, labels, and settings. ``x`` and ``y`` have shape ``(len(field), len(wavelength), Nx)`` and ``(len(field), len(wavelength), Ny)``. ``x_label``, ``y_label``, and ``value_label`` label the pupil axes and the values. ``.png`` draws one subplot per combination, with fields as rows and wavelengths as columns.

        :param list[str] paths: Full output paths. Each extension is ``.npz``, ``.mat``, or ``.png``. At least one path is required. An existing file is replaced.
        :param int | list[int] field: 1-based field number, or a list of them.
        :param int | list[int] wavelength: 1-based wavelength number, or a list of them.
        :param int sampling: Pupil sampling grid size.
        :param int | None surface: Surface number, or ``None`` for the image surface.
        :param bool remove_tilt: Remove the linear X and Y tilt from the data.
        :param bool reference_to_primary: Reference the wavefront to the primary wavelength's reference sphere.
        :param bool use_exit_pupil: Distort the pupil to the approximate exit pupil shape.
        :param str polarization: ``None``, ``Ex``, ``Ey``, or ``Ez``. A component adds its polarization phase to the optical path difference.
        :returns: The data shape.
        :rtype: dict[str, object]
        :raises ValueError: A path, field, wavelength, sampling, surface, polarization, or setting cannot be used, or the analysis fails.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: export_wavefront_map(
                system,
                paths,
                field,
                wavelength,
                sampling,
                surface,
                remove_tilt,
                reference_to_primary,
                use_exit_pupil,
                polarization,
            )
        )

    def first_order(self) -> dict[str, float | str | None]:
        """
        Return first-order values for the lens open in the OpticStudio window.

        The system is updated first. Lengths are in lens units. ``working_f_number`` is the on-axis value at the primary wavelength. ``total_length`` runs from surface 1 to the image surface.

        :returns: Effective focal length, entrance pupil diameter, paraxial and working F-numbers, and total length. A number is ``None`` when OpticStudio does not return a finite value. ``status`` is empty when the update reports nothing.
        :rtype: dict[str, float | str | None]
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(read_first_order)
