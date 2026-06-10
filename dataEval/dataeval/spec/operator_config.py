from __future__ import annotations

import copy
import json
from functools import lru_cache
from importlib.resources import files
from typing import Any


@lru_cache(maxsize=1)
def load_operator_config() -> dict[str, Any]:
    config_path = files("dataeval.spec").joinpath("operator_defaults.json")
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_operator_config(*path: str, default: Any = None) -> Any:
    node: Any = load_operator_config()
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return copy.deepcopy(default)
        node = node[key]
    return copy.deepcopy(node)
