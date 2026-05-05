from pydantic import BaseModel
from typing import List, Optional
from enum import Enum


class RuleStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    ERROR = "ERROR"


class ValidationResult(BaseModel):
    id: str
    name: str
    status: RuleStatus
    value: Optional[str] = None
    reference: str
    detail: Optional[str] = None


class ValidationCategory(BaseModel):
    category: str
    results: List[ValidationResult]


class ValidatorReport(BaseModel):
    url: Optional[str] = None
    total: int
    passed: int
    failed: int
    warnings: int
    errors: int
    categories: List[ValidationCategory]
