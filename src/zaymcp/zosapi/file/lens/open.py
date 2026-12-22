"""Open a lens file in the OpticStudio window."""

from pathlib import Path

from zaymcp.zosapi.errors import OpticStudioError


def open_lens(system, path: str, discard_changes: bool) -> None:
    """
    Load a lens from disk.

    :param system: Primary optical system on its owning STA thread.
    :param path: Full lens file path.
    :param discard_changes: Allow discarding unsaved changes.
    """

    if not isinstance(path, str):
        raise TypeError('path must be a full file path.')
    if not isinstance(discard_changes, bool):
        raise TypeError('discard_changes must be true or false.')

    filename = Path(path.strip())
    if not filename.is_absolute() or filename.suffix.lower() not in {'.zmx', '.zos'}:
        raise ValueError('path must be a full path to a .zmx or .zos file.')
    if not filename.is_file():
        raise ValueError(f'Lens file not found: {filename}')

    try:
        if system.NeedsSave and not discard_changes:
            raise ValueError(
                'The lens has unsaved changes. Save it, or pass discard_changes to replace it.'
            )
        loaded = system.LoadFile(str(filename), False)
    except (OpticStudioError, ValueError):
        raise
    except Exception as exc:
        raise ValueError(f'The lens could not be opened: {filename}. {exc}') from exc

    if not loaded:
        raise ValueError(f'The lens could not be opened: {filename}')
