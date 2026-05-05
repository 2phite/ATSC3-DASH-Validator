import traceback
from typing import Dict, List
from collections import defaultdict
from atsc3_validator.models import (
    RuleStatus,
    ValidationResult,
    ValidationCategory,
    ValidatorReport,
)
from atsc3_validator.rules.base import get_all_rules, CATEGORY_ORDER


def run_validation(mpd, segments=None, init_data=None, url=None) -> ValidatorReport:
    """Execute all registered rules against the provided MPD and optional segment data.

    Args:
        mpd: An MPDParser instance.
        segments: Optional dict of fetched segment binary data.
        init_data: Optional parsed init segment box structure.
        url: Optional source URL for the report.

    Returns:
        A ValidatorReport with categorized results.
    """
    rules = get_all_rules()
    results_by_category: Dict[str, List[ValidationResult]] = defaultdict(list)

    for rule in rules:
        try:
            result = rule["func"](mpd, segments=segments, init_data=init_data)
        except Exception as exc:
            result = ValidationResult(
                id=rule["id"],
                name=rule["name"],
                status=RuleStatus.ERROR,
                reference=rule["reference"],
                detail=f"Rule crashed: {type(exc).__name__}: {exc}\n{traceback.format_exc()}",
            )
        results_by_category[rule["category"]].append(result)

    categories = []
    for cat_name in CATEGORY_ORDER:
        if cat_name in results_by_category:
            categories.append(
                ValidationCategory(category=cat_name, results=results_by_category[cat_name])
            )
    for cat_name in results_by_category:
        if cat_name not in CATEGORY_ORDER:
            categories.append(
                ValidationCategory(category=cat_name, results=results_by_category[cat_name])
            )

    all_results = [r for cat in categories for r in cat.results]
    return ValidatorReport(
        url=url,
        total=len(all_results),
        passed=sum(1 for r in all_results if r.status == RuleStatus.PASS),
        failed=sum(1 for r in all_results if r.status == RuleStatus.FAIL),
        warnings=sum(1 for r in all_results if r.status == RuleStatus.WARN),
        errors=sum(1 for r in all_results if r.status == RuleStatus.ERROR),
        categories=categories,
    )
