"""Setup operations on the connected optical system."""

from zaymcp.zosapi._dispatch import SystemCall
from zaymcp.zosapi.setup.editors.lens_data import LENS
from zaymcp.zosapi.setup.editors.multi_configuration import MULTI
from zaymcp.zosapi.setup.system.explorer import row_editor, setting_group


class SetupOperations:
    """
    Run setup operations on the session's STA thread.

    :param call: Dispatch an operation with the primary optical system.
    """

    def __init__(self, call: SystemCall):
        self._call = call

    def system_data(self, name: str) -> dict[str, object] | list[dict[str, object]]:
        """
        Return one System Explorer section for the lens open in the OpticStudio window.

        :param str name: ``units``, ``aperture``, ``fields``, ``wavelengths``, ``environment``, ``polarization``, or ``ray_aiming``.
        :returns: The group values. Wavelengths are a list. The other groups are dictionaries.
        :rtype: dict[str, object] | list[dict[str, object]]
        :raises ValueError: ``name`` is not a setting group.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        section = setting_group(name)

        return self._call(lambda system: section.read(system.SystemData))

    def set_system_data(
        self, name: str, values: dict[str, object]
    ) -> dict[str, object] | list[dict[str, object]]:
        """
        Change keys in one System Explorer setting group and return the group.

        Only keys in ``values`` are written. Field points and the wavelength list are rows and stay unchanged.

        :param str name: Setting group. The same names as :meth:`system_data`.
        :param dict[str, object] values: Keys to change. The fields are the same as those returned by :meth:`system_data` for that group.
        :returns: The setting group after the change.
        :rtype: dict[str, object] | list[dict[str, object]]
        :raises ValueError: ``name`` is unknown, ``values`` is empty, or a key cannot be changed.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        if not values:
            raise ValueError('values must contain the keys to change.')

        section = setting_group(name)

        def change(system):
            section.write(system.SystemData, values)

            return section.read(system.SystemData)

        return self._call(change)

    def set_system_rows(
        self,
        name: str,
        action: str,
        number: int | None,
        values: dict[str, object] | None,
    ) -> list[dict[str, object]]:
        """
        Change, add, or remove one field point or wavelength, then return the rows.

        ``add`` appends a row. ``make_primary`` selects the primary wavelength.

        :param str name: ``fields`` or ``wavelengths``.
        :param str action: ``change``, ``add``, ``remove``, or ``make_primary``.
        :param int | None number: 1-based row. Required for ``change``, ``remove``, and ``make_primary``.
        :param dict[str, object] | None values: Keys to write. The fields are the same as those of one row returned by :meth:`system_data`.
        :returns: The rows after the change. Field rows are the field points.
        :rtype: list[dict[str, object]]
        :raises ValueError: ``name`` has no row list, or the action, number, or values cannot be applied.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        source, rows = row_editor(name)

        def change(system):
            data = getattr(system.SystemData, source)
            rows.edit(data, action, number, values)

            return rows.read(data)

        return self._call(change)

    def lens_data(self, surface: int | None = None) -> dict[str, object]:
        """
        Return Lens Data Editor surfaces for the lens open in the OpticStudio window.

        :param int | None surface: One surface number. ``None`` reads every surface. 0 is the object surface.
        :returns: Every surface, or the one requested surface. Each surface includes the parameter columns its type uses. The image surface omits ``thickness`` and ``thickness_solve``. ``tce`` and ``tce_solve`` are omitted when the surface does not use the TCE column.
        :rtype: dict[str, object]
        :raises ValueError: ``surface`` is outside the editor.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(lambda system: LENS.read(system.LDE, surface))

    def set_lens_rows(
        self, action: str, number: int | None, values: dict[str, object] | None
    ) -> dict[str, object]:
        """
        Change, insert, or remove one Lens Data Editor surface and return the editor.

        ``add`` inserts a surface at ``number``. Surfaces at that number and after move up.

        :param str action: ``change``, ``add``, or ``remove``.
        :param int | None number: Surface number. 0 is the object surface.
        :param dict[str, object] | None values: Keys to write. The fields are the same as those of one surface returned by :meth:`lens_data`. ``radius`` and ``thickness`` accept ``Infinity`` for an infinite length. A radius of 0 is returned as ``Infinity``. A thickness of 0 is zero. ``thickness`` and ``thickness_solve`` are rejected on the image surface. ``tce`` and ``tce_solve`` are rejected when the surface does not use the TCE column. ``type`` changes the surface type first. ``parameters`` maps column names such as ``Par1`` to a value or to ``value`` and ``solve``. ``radius_solve`` and the other cell solves set that cell's solve.
        :returns: The surfaces after the change.
        :rtype: dict[str, object]
        :raises ValueError: The action, number, or values cannot be applied.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def change(system):
            editor = system.LDE
            LENS.edit(editor, action, number, values)

            return LENS.read(editor)

        return self._call(change)

    def multi_configuration(self, operand: int | None = None) -> dict[str, object]:
        """
        Return the Multi-Configuration Editor for the lens open in the OpticStudio window.

        :param int | None operand: One 1-based operand number. ``None`` reads every operand.
        :returns: The current configuration, the configuration columns, and the operands. With ``operand``, that operand.
        :rtype: dict[str, object]
        :raises ValueError: ``operand`` is outside the editor.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(lambda system: MULTI.read(system.MCE, operand))

    def set_multi_configuration_rows(
        self,
        section: str,
        action: str,
        number: int | None,
        values: dict[str, object] | None,
    ) -> dict[str, object]:
        """
        Change one Multi-Configuration Editor operand or configuration and return the editor.

        ``add`` inserts at ``number``. Following operands or configurations move up.

        :param str section: ``operand`` or ``configuration``.
        :param str action: ``change``, ``add``, ``remove``, or ``make_current``.
        :param int | None number: 1-based operand or configuration number.
        :param dict[str, object] | None values: Keys to write. For an operand, the fields are the same as those of one operand returned by :meth:`multi_configuration`. ``type`` changes the operand type first. ``parameters`` maps ``Param1``, ``Param2``, or ``Param3`` to an integer. ``cells`` maps a configuration number to a value or to ``value`` and ``solve``. For a new configuration, ``copy`` copies the current configuration's cells.
        :returns: The editor after the change.
        :rtype: dict[str, object]
        :raises ValueError: The section, action, number, or values cannot be applied.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def change(system):
            editor = system.MCE
            MULTI.edit(editor, section, action, number, values)

            return MULTI.read(editor)

        return self._call(change)
