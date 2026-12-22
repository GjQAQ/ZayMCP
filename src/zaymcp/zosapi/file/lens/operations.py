"""Lens operations on the connected optical system."""

from zaymcp.zosapi._dispatch import SystemCall
from zaymcp.zosapi.file.lens.new import new_lens
from zaymcp.zosapi.file.lens.open import open_lens
from zaymcp.zosapi.file.lens.save import save_lens
from zaymcp.zosapi.model.fields import text


class LensOperations:
    """
    Run lens operations on the session's STA thread.

    :param call: Dispatch an operation with the primary optical system.
    """

    def __init__(self, call: SystemCall):
        self._call = call

    def system_file(self):
        """
        Return the file path of the lens open in the OpticStudio window.

        :returns: The lens file path. An unsaved system returns an empty string.
        :rtype: str
        :raises OpticStudioError: The session is already closed.
        """

        # SystemFile is the path of the lens open in the OpticStudio window.
        return self._call(lambda system: str(system.SystemFile))

    def metadata(self) -> dict[str, str | bool]:
        """
        Return identity details for the lens open in the OpticStudio window.

        :returns: The file path and name, title, author, and notes, the sequential or non-sequential mode, and whether the file has unsaved changes.
        :rtype: dict[str, str | bool]
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self._call(_read_lens_file)

    def new(self, discard_changes: bool = False) -> dict[str, str | bool]:
        """
        Replace the lens open in the OpticStudio window with a new lens.

        Unsaved changes are discarded only when ``discard_changes`` is true. A lens with unsaved changes is left open otherwise. The new lens has not been saved.

        :param bool discard_changes: True discards unsaved changes. False refuses when the lens needs to be saved.
        :returns: The lens identity after the new lens is created. The fields are the same as those returned by :meth:`metadata`.
        :rtype: dict[str, str | bool]
        :raises ValueError: The lens has unsaved changes and ``discard_changes`` is false, or OpticStudio cannot create the lens.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def write(system):
            new_lens(system, discard_changes)

            return _read_lens_file(system)

        return self._call(write)

    def open(self, path: str, discard_changes: bool = False) -> dict[str, str | bool]:
        """
        Open a lens file in the connected OpticStudio window.

        :param str path: Full path of an existing lens file.
        :param bool discard_changes: Allow discarding unsaved changes to the current lens.
        :returns: Lens identity as returned by :meth:`metadata`.
        :rtype: dict[str, str | bool]
        :raises ValueError: The path is invalid, unsaved changes prevent replacement, or loading fails.
        :raises OpticStudioError: The session is closed or OpticStudio cannot answer.
        """

        def write(system):
            open_lens(system, path, discard_changes)
            return _read_lens_file(system)

        return self._call(write)

    def save(self, path: str | None = None) -> dict[str, str | bool]:
        """
        Save the lens open in the OpticStudio window.

        Omit ``path`` to save the current file. Pass a full path to save the lens as a new file. An existing file at that path is replaced. A lens that has never been saved needs a path.

        :param str | None path: Full path of the new lens file. ``None`` saves the current file.
        :returns: The lens identity after the save. The fields are the same as those returned by :meth:`metadata`.
        :rtype: dict[str, str | bool]
        :raises ValueError: The lens has no current file, ``path`` is not a full path, or OpticStudio cannot save.
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        def write(system):
            save_lens(system, path)

            return _read_lens_file(system)

        return self._call(write)


def _read_lens_file(system) -> dict[str, str | bool]:
    # Read on the ZOS-API thread. Title, author, and notes are the System Explorer Title/Notes fields.
    title_notes = system.SystemData.TitleNotes

    return {
        'file': text(system.SystemFile),
        'name': text(system.SystemName),
        'title': text(title_notes.Title),
        'author': text(title_notes.Author),
        'notes': text(title_notes.Notes),
        'mode': str(system.Mode),
        'needs_save': bool(system.NeedsSave),
        'is_project_directory': bool(system.IsProjectDirectory),
    }
