"""Reusable design-pattern helpers."""

from __future__ import annotations

import threading
from abc import ABCMeta
from typing import Any, ClassVar


class Singleton(ABCMeta):
    """Thread-safe metaclass implementing the singleton pattern.

    The instance is created once per class; subsequent constructor calls return
    the existing instance and ignore new arguments.  This is intentional: a
    singleton that silently reconfigures itself is a source of subtle bugs.
    """

    _instances: ClassVar[dict[type[Any], Any]] = {}
    _lock: ClassVar[threading.Lock] = threading.Lock()

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        """Return the process-wide instance of ``cls``.

        Args:
            *args: Positional arguments forwarded on the first call only.
            **kwargs: Keyword arguments forwarded on the first call only.

        Returns:
            The singleton instance.
        """
        instance = Singleton._instances.get(cls)
        if instance is not None:
            return instance

        with Singleton._lock:
            instance = Singleton._instances.get(cls)
            if instance is None:  # pragma: no branch - race-only second check
                instance = super().__call__(*args, **kwargs)
                Singleton._instances[cls] = instance
        return instance
