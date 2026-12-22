"""Locate and validate the supported OpticStudio installation."""

import os
import winreg

from zaymcp.zosapi.errors import OpticStudioError

#: OpticStudio release this server supports.
SUPPORTED_RELEASE: str = '2024 R2'


def locate_opticstudio(directory: str | None) -> str:
    """
    Return the OpticStudio installation directory.

    Zemax's helper is asked first. When ``directory`` is omitted and that cannot find OpticStudio, ``OPTICSTUDIO_DIRECTORY`` is used.

    :param str | None directory: Installation directory. ``None`` asks Zemax's helper, then the environment variable.
    :returns: The installation directory.
    :rtype: str
    :raises OpticStudioError: OpticStudio cannot be located.
    """

    import ZOSAPI_NetHelper

    # Initialize() asks NetHelper where OpticStudio is installed.
    initializer = ZOSAPI_NetHelper.ZOSAPI_Initializer

    if directory:
        if not initializer.Initialize(directory):
            raise OpticStudioError(f'Unable to initialize OpticStudio at {directory}.')
    elif not initializer.Initialize():
        directory = os.environ.get('OPTICSTUDIO_DIRECTORY')

        if not directory:
            raise OpticStudioError(
                'Unable to locate OpticStudio. Set OPTICSTUDIO_DIRECTORY to the installation directory.'
            )

        if not initializer.Initialize(directory):
            raise OpticStudioError(f'Unable to initialize OpticStudio at {directory}.')

    return str(initializer.GetZemaxDirectory())


def require_supported_release(directory: str) -> None:
    """
    Reject an OpticStudio installation that is not the supported release.

    :param str directory: Installation directory that contains ``OpticStudio.exe``.
    :raises OpticStudioError: The product version is not 2024 R2.
    """

    import System.Diagnostics

    executable = os.path.join(directory, 'OpticStudio.exe')
    info = System.Diagnostics.FileVersionInfo.GetVersionInfo(executable)
    numbers = str(info.ProductVersion).split('.')

    if numbers[:2] != ['24', '2']:
        raise OpticStudioError(
            f'OpticStudio {SUPPORTED_RELEASE} is the supported release. Found {info.ProductVersion}.'
        )


def net_helper_path() -> str:
    """
    Return the path of ``ZOSAPI_NetHelper.dll`` in the Zemax data folder.

    :returns: The helper assembly path.
    :rtype: str
    :raises OSError: The Zemax registry key or ``ZemaxRoot`` value is missing.
    """

    # ZemaxRoot is the data folder OpticStudio created, not the program directory.
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Zemax')

    try:
        root, _value_type = winreg.QueryValueEx(key, 'ZemaxRoot')
    finally:
        winreg.CloseKey(key)

    # "ZemaxData" folder under installation directory of zemax
    return os.path.join(root, 'ZOS-API', 'Libraries', 'ZOSAPI_NetHelper.dll')
