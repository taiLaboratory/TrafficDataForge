from __future__ import annotations

import os

from app.models import RuntimeStatus

_FORMAT_RUNTIME_CACHE: dict[str, set[str]] | None = None


def check_runtime() -> RuntimeStatus:
    is_available = os.getenv("DATUMARO_AVAILABLE", "1") == "1"
    return RuntimeStatus(
        datumaro_installed=is_available,
        datumaro_version="mocked" if is_available else None,
        missing_dependencies=[] if is_available else ["datumaro"],
    )


def get_datumaro_runtime_formats() -> dict[str, set[str]]:
    global _FORMAT_RUNTIME_CACHE
    if _FORMAT_RUNTIME_CACHE is not None:
        return _FORMAT_RUNTIME_CACHE

    input_formats: set[str] = set()
    output_formats: set[str] = set()
    try:
        from datumaro.components.environment import Environment

        env = Environment()
        input_formats = set(env.importers._items.keys())
        output_formats = set(env.exporters._items.keys())
    except Exception:
        input_formats = set()
        output_formats = set()

    _FORMAT_RUNTIME_CACHE = {
        "input": input_formats,
        "output": output_formats,
        "all": input_formats | output_formats,
    }
    return _FORMAT_RUNTIME_CACHE
