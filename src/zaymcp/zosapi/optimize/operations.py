"""Optimization operations on the connected optical system."""

from zaymcp.zosapi._dispatch import SystemCall
from zaymcp.zosapi.optimize.automatic_optimization.local_optimization import (
    run_local_optimization,
)
from zaymcp.zosapi.optimize.automatic_optimization.merit_function import (
    MERIT,
    calculate_merit,
)
from zaymcp.zosapi.optimize.automatic_optimization.optimization_wizard import (
    apply_optimization_wizard,
)


class OptimizationOperations:
    """
    Run optimization operations on the session's STA thread.

    :param call: Dispatch an operation with the primary optical system.
    """

    def __init__(self, call: SystemCall):
        self._call = call

    def merit_function(self, operand: int | None = None) -> dict[str, object]:
        """
        Return Merit Function Editor operands for the lens open in the OpticStudio window.

        :param int | None operand: One 1-based operand number. ``None`` reads every operand.
        :returns: Every operand, or the one requested operand. Each operand includes the parameter columns its type uses. ``target``, ``weight``, ``value``, and ``contribution`` are omitted when the operand does not use them.
        :rtype: dict[str, object]
        :raises ValueError: ``operand`` is outside the editor.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(lambda system: MERIT.read(system.MFE, operand))

    def set_merit_rows(
        self, action: str, number: int | None, values: dict[str, object] | None
    ) -> dict[str, object]:
        """
        Change, insert, or remove one Merit Function Editor operand and return the editor.

        ``add`` inserts an operand at ``number``. Operands at that number and after move up.

        :param str action: ``change``, ``add``, or ``remove``.
        :param int | None number: 1-based operand number.
        :param dict[str, object] | None values: Keys to write. The fields are the same as those of one operand returned by :meth:`merit_function`. ``type`` changes the operand type first. ``parameters`` maps column names such as ``Param1`` to new values. ``target`` and ``weight`` are rejected when the operand does not use them.
        :returns: The operands after the change.
        :rtype: dict[str, object]
        :raises ValueError: The action, number, or values cannot be applied.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def change(system):
            editor = system.MFE
            MERIT.edit(editor, action, number, values)

            return MERIT.read(editor)

        return self._call(change)

    def apply_optimization_wizard(
        self, values: dict[str, object] | None = None
    ) -> dict[str, object]:
        """
        Apply the Optimization Wizard and return the settings and operands.

        The wizard is reset to its dialog defaults. Keys in ``values`` then replace those defaults. Omit ``values`` to keep every default. Operands from the wizard's Start At row through the end of the editor are replaced. ``value`` and ``contribution`` are whatever the editor shows after that, and are not calculated.

        :param dict[str, object] | None values: Wizard controls to change. The fields are the same as ``settings`` in the result. A glass or air thickness turns that boundary on when its checkbox is omitted. ``configuration`` selects one configuration, and ``field`` selects one field, when the matching "all" checkbox is omitted.
        :returns: ``settings`` and ``operands``. ``settings`` are the wizard controls that were applied. Each operand has the same fields as :meth:`merit_function`.
        :rtype: dict[str, object]
        :raises ValueError: A wizard setting cannot be applied.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(lambda system: apply_optimization_wizard(system.MFE, values))

    def calculate_merit_function(self) -> dict[str, object]:
        """
        Calculate the merit function and return its value and the operands.

        ``value`` and ``contribution`` on each operand are the numbers from this calculation.

        :returns: ``merit`` and ``operands``. ``merit`` is ``None`` when OpticStudio does not return a finite value. Each operand has the same fields as :meth:`merit_function`.
        :rtype: dict[str, object]
        :raises ValueError: The merit function cannot be calculated.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(lambda system: calculate_merit(system.MFE))

    def run_local_optimization(
        self, algorithm: str = 'DampedLeastSquares', cycles: str = 'Automatic'
    ) -> dict[str, object]:
        """
        Run local optimization on the lens open in the OpticStudio window.

        The call waits until the run finishes. The core count stays at the value already set in the Optimize dialog.

        :param str algorithm: ``DampedLeastSquares`` or ``OrthogonalDescent``.
        :param str cycles: ``Automatic``, ``Fixed_1_Cycle``, ``Fixed_5_Cycles``, ``Fixed_10_Cycles``, or ``Fixed_50_Cycles``.
        :returns: The algorithm, cycle count, number of variables and targets, and the merit function before and after the run. A merit value is ``None`` when OpticStudio does not return a finite number.
        :rtype: dict[str, object]
        :raises ValueError: The algorithm or cycles cannot be used, the lens has no variable or no target, or the run does not finish.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(
            lambda system: run_local_optimization(system, algorithm, cycles)
        )
