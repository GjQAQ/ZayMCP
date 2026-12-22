Connection
==========

:class:`~zaymcp.zosapi.session.OpticStudioSession` owns the Interactive Extension connection for this process.
Creating a session starts the STA thread and connects to the OpticStudio window that is waiting.
Tools use the session attributes ``lens``, ``setup``, ``optimization``, and ``analysis`` to run operations on that thread.
Close the session with :meth:`~zaymcp.zosapi.session.OpticStudioSession.close`, or use it as a context manager.

:data:`~zaymcp.zosapi.installation.SUPPORTED_RELEASE` is the release this server accepts.
:exc:`~zaymcp.zosapi.errors.OpticStudioError` is raised when OpticStudio cannot be located or cannot answer.

.. automodule:: zaymcp.zosapi.session
   :members:
   :exclude-members: OpticStudioError

.. automodule:: zaymcp.zosapi.errors
   :members:
   :show-inheritance:

Installation
------------

.. automodule:: zaymcp.zosapi.installation
   :members:

Lens operations
---------------

.. automodule:: zaymcp.zosapi.file.lens.operations
   :members:

Setup operations
----------------

.. automodule:: zaymcp.zosapi.setup.operations
   :members:

Optimization operations
-----------------------

.. automodule:: zaymcp.zosapi.optimize.operations
   :members:

Analysis operations
-------------------

.. automodule:: zaymcp.zosapi.analyze.operations
   :members:
