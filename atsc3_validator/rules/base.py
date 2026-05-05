from typing import Callable, Dict, List

_registry: List[Dict] = []

CATEGORY_ORDER = [
    "MPD Structure",
    "XSD Schema",
    "ATSC3 Profile",
    "ATSC3 HEVC (A/341)",
    "Segment Structure",
    "Timing",
    "Codec",
    "Cross-Validation",
]


def register_rule(id: str, name: str, category: str, reference: str):
    """Decorator to register a validation rule function.

    The decorated function must accept (mpd, segments=None, init_data=None)
    and return a ValidationResult.
    """
    def decorator(func: Callable):
        _registry.append({
            "id": id,
            "name": name,
            "category": category,
            "reference": reference,
            "func": func,
        })
        return func
    return decorator


def get_all_rules() -> List[Dict]:
    """Return all registered rules, ordered by category then registration order."""
    order_map = {cat: i for i, cat in enumerate(CATEGORY_ORDER)}
    return sorted(_registry, key=lambda r: (order_map.get(r["category"], 999),))
