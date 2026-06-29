"""Internal: convert dataclass models to JSON-compatible dicts.

Used by the CLI to serialize parsed models. The ``raw`` field on each model
is excluded by default to give clean output; pass ``include_raw=True`` to
preserve the original API payload nested under each model.
"""

from __future__ import annotations

import dataclasses
from datetime import date, datetime
from typing import Any


def to_jsonable(obj: Any, include_raw: bool = False) -> Any:
    """Recursively convert ``obj`` into JSON-serializable primitives.

    Args:
        obj: A dataclass, dict, list, tuple, date/datetime, or primitive.
        include_raw: If False (default), strip ``raw`` fields from any
            dataclass to give a clean typed view. If True, keep them.

    Returns:
        A structure that ``json.dumps`` can serialize directly.
    """
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        result: dict[str, Any] = {}
        for f in dataclasses.fields(obj):
            if not include_raw and f.name == "raw":
                continue
            result[f.name] = to_jsonable(getattr(obj, f.name), include_raw)
        return result

    if isinstance(obj, dict):
        return {str(k): to_jsonable(v, include_raw) for k, v in obj.items()}

    if isinstance(obj, (list, tuple)):
        return [to_jsonable(x, include_raw) for x in obj]

    if isinstance(obj, (date, datetime)):
        return obj.isoformat()

    return obj
