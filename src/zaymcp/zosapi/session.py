"""A connection to one open OpticStudio window.

ZOS-API calls run on a single STA thread. The user opens Interactive
Extension first. An instance number of 0 attaches to whichever window is
waiting. The installation is located through Zemax's own helper. When that
cannot find OpticStudio, set OPTICSTUDIO_DIRECTORY to the installation
directory.
"""

import ctypes
import logging
import os
import queue
import threading
from collections.abc import Callable
from typing import Any

from zaymcp.zosapi.analyze.operations import AnalysisOperations
from zaymcp.zosapi.errors import OpticStudioError
from zaymcp.zosapi.file.lens.operations import LensOperations
from zaymcp.zosapi.installation import (
    SUPPORTED_RELEASE,
    installation_version,
    locate_opticstudio,
    net_helper_path,
    warn_if_unexpected_release,
)
from zaymcp.zosapi.model.fields import text
from zaymcp.zosapi.optimize.operations import OptimizationOperations
from zaymcp.zosapi.setup.operations import SetupOperations

__all__ = [
    'SUPPORTED_RELEASE',
    'OpticStudioError',
    'OpticStudioSession',
]

#: COM apartment of the thread that owns the ZOS-API objects. 2 is an STA.
COINIT_APARTMENTTHREADED: int = 2


class OpticStudioSession:
    """
    Own one Interactive Extension connection and the thread that calls it.

    :param int instance: OpticStudio instance number. ``0`` attaches to whichever window is waiting.
    :param str directory: Installation directory. When omitted, Zemax's helper locates it, then ``OPTICSTUDIO_DIRECTORY`` is used.
    :raises OpticStudioError: OpticStudio cannot be located, or the connection fails.
    """

    #: OpticStudio installation directory this session is connected to.
    installation_directory: str

    def __init__(self, instance: int = 0, directory: str | None = None):
        #: OpticStudio instance number. ``0`` attaches to whichever window is waiting.
        self.instance: int = instance
        #: Installation directory passed to this session.
        #: ``None`` means Zemax's helper locates OpticStudio, then ``OPTICSTUDIO_DIRECTORY`` is used.
        self.directory: str | None = directory
        # The queue, thread, and ZOS-API objects are usable only on this session's thread.
        self._jobs = queue.Queue()
        self._ready = threading.Event()
        self._startup_error = None
        self._closed = False
        self._application = None
        self._system = None
        self._thread = threading.Thread(target=self._run, name='zos-api')

        self._thread.start()
        self._ready.wait()

        if self._startup_error is not None:
            self._closed = True
            self._thread.join()
            raise self._startup_error

        #: Lens operations on this session.
        self.lens: LensOperations = LensOperations(self._call_system)
        #: Setup operations on this session.
        self.setup: SetupOperations = SetupOperations(self._call_system)
        #: Optimization operations on this session.
        self.optimization: OptimizationOperations = OptimizationOperations(
            self._call_system
        )
        #: Analysis operations on this session.
        self.analysis: AnalysisOperations = AnalysisOperations(self._call_system)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

        # False means an exception from the with-block still propagates.
        return False

    def close(self):
        """
        Disconnect from Interactive Extension and stop the ZOS-API thread.

        Calling this again does nothing.
        """

        if self._closed:
            return

        self._closed = True
        self._jobs.put(None)
        self._thread.join()

    def version(self) -> dict[str, str | int]:
        """
        Return version details for the connected OpticStudio.

        :returns: Product, file, and ZOS-API version fields, plus the license and connection mode of this window.
        :rtype: dict[str, str | int]
        :raises OpticStudioError: The session is already closed, or OpticStudio cannot answer.
        """

        return self.call(self._read_version)

    def _call_system[T](self, operation: Callable[[Any], T]) -> T:
        # Resolve the primary system only after the worker dequeues the job.
        return self.call(lambda: operation(self._system))

    def call(self, function):
        """
        Run a function on the ZOS-API thread and return its result.

        An exception raised by ``function`` propagates to the caller.

        :param function: Called on the session thread.
        :returns: The value returned by ``function``.
        :raises OpticStudioError: The session is already closed.
        """

        # Hand function to the ZOS-API thread and wait for its result.
        if self._closed:
            raise OpticStudioError('The OpticStudio session is closed.')

        done = queue.Queue(maxsize=1)
        self._jobs.put((function, done))
        ok, value = done.get()

        if not ok:
            raise value

        return value

    def _run(self):
        # Body of the ZOS-API thread: connect, then run queued calls until close.
        try:
            _initialize_sta()
            self._connect()
        except Exception as exc:  # noqa: BLE001
            self._startup_error = exc
            self._close_application()
            self._ready.set()

            return

        self._ready.set()

        try:
            while True:
                item = self._jobs.get()

                if item is None:
                    break

                function, done = item

                try:
                    done.put((True, function()))
                except Exception as exc:  # noqa: BLE001
                    done.put((False, exc))
        finally:
            self._close_application()
            ctypes.windll.ole32.CoUninitialize()

    def _connect(self):
        import pythonnet

        # ZOS-API is built on .NET Framework, so pythonnet must load that runtime.
        pythonnet.load('netfx')

        import clr

        # NetHelper locates the OpticStudio installation. It ships in the Zemax data folder.
        clr.AddReference(net_helper_path())

        directory = locate_opticstudio(self.directory)
        version = installation_version(directory)
        warn_if_unexpected_release('the installation directory', version)
        self.installation_directory = directory

        # These two assemblies are the ZOS-API itself, loaded from that installation.
        clr.AddReference(os.path.join(directory, 'ZOSAPI.dll'))
        clr.AddReference(os.path.join(directory, 'ZOSAPI_Interfaces.dll'))

        import ZOSAPI

        logging.getLogger(__name__).info(
            'Found OpticStudio %s at %s', version, directory
        )
        connection = ZOSAPI.ZOSAPI_Connection()

        if connection is None:
            raise OpticStudioError('Unable to initialize the ZOS-API connection.')

        # Attach to the Interactive Extension dialog the user already opened.
        # Instance 0 means whichever waiting window is available.
        running = _opticstudio_running()
        application = connection.ConnectAsExtension(self.instance)

        if application is None:
            raise OpticStudioError(_extension_unavailable(running))

        # Without a waiting extension, ZOS-API starts a Server-mode application that has no license.
        # A real Interactive Extension connection reports Plugin mode.
        if application.Mode != ZOSAPI.ZOSAPI_Mode.Plugin:
            application.CloseApplication()
            raise OpticStudioError(_extension_unavailable(running))

        # The open seat must include a license that allows ZOS-API use.
        if not application.IsValidLicenseForAPI:
            status = str(application.LicenseStatus)
            application.CloseApplication()
            raise OpticStudioError(
                f'The license is not valid for the ZOS-API ({status}).'
            )

        # PrimarySystem is the lens currently displayed in that window.
        system = application.PrimarySystem

        if system is None:
            application.CloseApplication()
            raise OpticStudioError('Unable to acquire the primary system.')

        self._application = application
        self._system = system

        # A waiting window can belong to a different installation.
        try:
            release = f'{application.ZOSMajorVersion}.{application.ZOSMinorVersion}'
        except Exception as exc:  # noqa: BLE001
            logging.getLogger(__name__).warning(
                'Could not check the connected OpticStudio version: %s', exc
            )
        else:
            if release != '.'.join(version.split('.')[:2]):
                warn_if_unexpected_release('the connected window', release)

    def _read_version(self) -> dict[str, str | int]:
        # Read on the ZOS-API thread. File versions come from OpticStudio.exe; the rest come from the open application.
        import System.Diagnostics

        executable = os.path.join(self.installation_directory, 'OpticStudio.exe')
        info = System.Diagnostics.FileVersionInfo.GetVersionInfo(executable)
        application = self._application

        return {
            'product_name': text(info.ProductName),
            'product_version': text(info.ProductVersion),
            'file_version': text(info.FileVersion),
            'file_description': text(info.FileDescription),
            'opticstudio_version': int(application.OpticStudioVersion),
            'zos_major_version': int(application.ZOSMajorVersion),
            'zos_minor_version': int(application.ZOSMinorVersion),
            'zos_service_pack': int(application.ZOSSPVersion),
            'license_status': str(application.LicenseStatus),
            'mode': str(application.Mode),
            'installation_directory': self.installation_directory,
            'supported_release': SUPPORTED_RELEASE,
        }

    def _close_application(self):
        application = self._application
        self._application = None
        self._system = None

        if application is not None:
            # For an Interactive Extension this ends the external connection.
            application.CloseApplication()


def _initialize_sta():
    # Mark this thread as the COM apartment that will own the ZOS-API objects.
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    ole32.CoInitializeEx.restype = ctypes.c_long
    result = ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)

    if result < 0:
        raise OpticStudioError('The ZOS-API thread could not join an STA.')


def _opticstudio_running() -> bool:
    # Checked before ConnectAsExtension, which can start a Server-mode process of its own.
    import System.Diagnostics

    return len(System.Diagnostics.Process.GetProcessesByName('OpticStudio')) > 0


def _extension_unavailable(running: bool) -> str:
    # ConnectAsExtension reports a missing extension as a Server-mode application with no license.
    if running:
        return (
            'OpticStudio is running, but no Interactive Extension session is waiting. '
            'In OpticStudio, open Programming > ZOS-API.NET Applications > Interactive Extension, '
            'then try again. Only one external program can be connected at a time.'
        )

    return (
        'OpticStudio is not running. Start OpticStudio, open Programming > ZOS-API.NET Applications '
        '> Interactive Extension, then try again.'
    )
