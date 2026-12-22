"""Contract between the session and its operation groups."""

from collections.abc import Callable
from typing import Any, Protocol


class SystemCall(Protocol):
    """Run an operation with the primary system on the session's STA thread."""

    def __call__[T](self, operation: Callable[[Any], T], /) -> T: ...
