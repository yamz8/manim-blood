"""JSON encoding for reference fixtures.

Floats are JSON numbers. Nothing in a fixture is a timestamp or an absolute path.
"""

from __future__ import annotations

import inspect
import json
import math
import warnings
from pathlib import Path

import numpy as np


class NonFinite(ValueError):
    pass


def sanitize(text: str) -> str:
    text = str(text)
    home = str(Path.home())
    if home:
        text = text.replace(home, "$HOME")
    return text


def source_of(obj) -> str:
    path = Path(inspect.getfile(obj)).as_posix()
    marker = "/manimlib/"
    index = path.rfind(marker)
    if index < 0:
        raise RuntimeError("definition is not under manimlib")
    line = inspect.getsourcelines(obj)[1]
    return f"{path[index + 1:]}:{line}"


def module_path(module) -> str:
    path = Path(inspect.getfile(module)).as_posix()
    marker = "/manimlib/"
    index = path.rfind(marker)
    if index < 0:
        raise RuntimeError("module is not under manimlib")
    return path[index + 1:]


def _is_numeric_tree(value) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, (list, tuple)):
        return all(_is_numeric_tree(item) for item in value)
    return False


def maybe_array(value):
    """Turn a list or tuple of numbers into a float64 ndarray. Leave the rest."""
    if isinstance(value, (list, tuple)) and value and _is_numeric_tree(value):
        return np.asarray(value, dtype=np.float64)
    return value


def _is_colour(value) -> bool:
    kind = type(value)
    return kind.__name__ == "Color" and kind.__module__.split(".", 1)[0] == "colour"


def to_jsonable(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise NonFinite("non-finite float")
        return value
    if isinstance(value, complex):
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            raise NonFinite("non-finite complex")
        return {"im": float(value.imag), "re": float(value.real)}
    if isinstance(value, np.ndarray):
        if value.dtype.kind in "fc" and value.size and not np.isfinite(value).all():
            raise NonFinite("non-finite array")
        return to_jsonable(value.tolist())
    if isinstance(value, np.generic):
        return to_jsonable(value.item())
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if _is_colour(value):
        hex_code = value.get_hex_l().upper()
        if not hex_code.startswith("#"):
            hex_code = "#" + hex_code
        return {"hex": hex_code, "rgb": [float(channel) for channel in value.get_rgb()]}
    raise TypeError(f"cannot encode {type(value).__name__}")


def f32_nested(array: np.ndarray):
    """``float(x)`` of each element of a float32 array, keeping the shape."""
    array = np.asarray(array)
    if array.dtype != np.float32:
        raise TypeError(f"expected float32, got {array.dtype}")
    if array.ndim == 0:
        return float(array)
    return [f32_nested(array[index]) for index in range(array.shape[0])]


def f32_field(array: np.ndarray):
    array = np.array(array, copy=True)
    nested = f32_nested(array)
    # An empty (0, k) record column is an empty list. The column count is not
    # in the JSON; point_count is 0 and the dtype note says what a point is.
    if array.size == 0:
        if nested != []:
            raise RuntimeError("empty float32 array did not become an empty list")
        return nested
    restored = np.array(nested, dtype=np.float32)
    if restored.shape != array.shape or not np.array_equal(restored, array):
        raise RuntimeError(
            "float32 value did not round-trip through Python float "
            f"(shape {array.shape} -> {restored.shape})"
        )
    return nested


def defaults_of(func) -> dict:
    out = {}
    for name, param in inspect.signature(func).parameters.items():
        if param.default is inspect.Parameter.empty:
            continue
        default = param.default
        if callable(default):
            out[name] = f"<function {getattr(default, '__name__', 'callable')}>"
        else:
            out[name] = to_jsonable(default)
    return out


def execute(func, recorded, call_args=(), call_kwargs=None, label=None):
    case = {"args": to_jsonable(recorded)}
    if label is not None:
        case["label"] = label
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = func(*call_args, **(call_kwargs or {}))
        case["result"] = to_jsonable(result)
        if caught:
            case["warnings"] = [
                sanitize(f"{item.category.__name__}: {item.message}")
                for item in caught
            ]
        return case
    except NonFinite:
        case["error"] = "non_finite"
        case["message"] = "result contains nan or inf"
        return case
    except Exception as exc:
        case["error"] = type(exc).__name__
        case["message"] = sanitize(str(exc))
        return case


def call(func, label, **kwargs):
    call_kwargs = {key: maybe_array(value) for key, value in kwargs.items()}
    return execute(func, kwargs, call_kwargs=call_kwargs, label=label)


def write_json(path: Path, document) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if "/home/" in text or str(Path.home()) in text:
        raise RuntimeError(f"refusing to write an absolute path into {path.name}")
    path.write_text(text)


def load_json(path: Path):
    return json.loads(path.read_text())
