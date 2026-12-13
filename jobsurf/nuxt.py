"""Decoder for Nuxt 3 `<script id="__NUXT_DATA__">` payloads."""

import json
import re
from typing import Any

_NUXT_WRAPPER_TYPES = frozenset({
    "ShallowReactive",
    "Reactive",
    "Ref",
    "ShallowRef",
})
_NUXT_EMPTY_TYPES = frozenset({
    "EmptyRef",
    "EmptyShallowRef",
})
_NUXT_DATA_RE = re.compile(
    r'<script[^>]*id=["\']__NUXT_DATA__["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def extract_nuxt_data(html: str) -> Any:
    """Extract and dereference the Nuxt 3 payload from an HTML document."""
    match = _NUXT_DATA_RE.search(html)
    if not match:
        raise ValueError("Could not find __NUXT_DATA__ script tag in HTML")
    arr = json.loads(match.group(1))
    if not isinstance(arr, list) or not arr:
        raise ValueError("Invalid __NUXT_DATA__ payload: expected non-empty JSON list")
    return deref_nuxt_payload(arr)


def deref_nuxt_payload(arr: list[Any], *, max_depth: int = 24) -> Any:
    """Resolve Nuxt 3 index-referenced payload array into regular Python objects."""
    memo: dict[tuple[int, int], Any] = {}

    def _resolve(index: int, depth: int) -> Any:
        if depth > max_depth or index < 0 or index >= len(arr):
            return None
        val = arr[index]
        if isinstance(val, dict):
            return {
                k: (_resolve(v, depth + 1) if isinstance(v, int) else v)
                for k, v in val.items()
            }
        if isinstance(val, list):
            if val and isinstance(val[0], str):
                tag = val[0]
                if tag in _NUXT_EMPTY_TYPES:
                    return None
                if tag in _NUXT_WRAPPER_TYPES and len(val) > 1 and isinstance(val[1], int):
                    return _resolve(val[1], depth + 1)
            return [
                (_resolve(item, depth + 1) if isinstance(item, int) else item)
                for item in val
            ]
        return val

    # Avoid unused variable lint; memo not used because depth limits prevent cycles safely.
    _ = memo
    return _resolve(0, 0)
