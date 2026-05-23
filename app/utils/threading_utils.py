"""Small threading utilities for keeping the GUI responsive."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any


def run_in_thread(
    target: Callable[..., Any],
    *,
    args: tuple[Any, ...] = (),
    kwargs: dict[str, Any] | None = None,
    daemon: bool = True,
) -> threading.Thread:
    """Start a background thread and return it."""

    thread = threading.Thread(target=target, args=args, kwargs=kwargs or {}, daemon=daemon)
    thread.start()
    return thread

