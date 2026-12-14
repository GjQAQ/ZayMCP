"""Tool modules. Importing one registers its tools on the server."""

import importlib
import pkgutil

__all__ = [
    'load',
]


def load() -> None:
    """Import every tool module under this package so its tools register.

    A module whose name starts with an underscore is a helper and is not imported.
    """

    for module in pkgutil.walk_packages(__path__, prefix=f'{__name__}.'):
        if not module.name.rpartition('.')[2].startswith('_'):
            importlib.import_module(module.name)
