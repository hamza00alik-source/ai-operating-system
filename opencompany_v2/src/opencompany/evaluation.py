"""Deterministic, offline regression checks for local model candidates."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    prompt: str
    required_terms: tuple[str, ...] = ()
    forbidden_terms: tuple[str, ...] = ()
    critical: bool = False

    def validate(self):
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("case_id is required")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ValueError("prompt is required")
        for field_name, values in (("required_terms", self.required_terms), ("forbidden_terms", self.forbidden_terms)):
            if not isinstance(values, tuple) or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{field_name} must be a tuple of non-empty strings")
        if set(self.required_terms) & set(self.forbidden_terms):
            raise ValueError("A term cannot be both required and forbidden")
        return self

def evaluate_local_model(runtime, cases: Iterable[EvaluationCase], *, max_tokens: int = 192) -> dict:
    """Run a fixed suite against a local runtime; no network or hosted evaluator."""
    case_list = tuple(cases)
    if not case_list:
        raise ValueError("At least one evaluation case is required")
    if len({case.case_id for case in case_list}) != len(case_list):
        raise ValueError("Evaluation case IDs must be unique")
    results = []
    critical_passed = True
    passed_count = 0
    for case in case_list:
        case.validate()
        generation = runtime.generate(case.prompt, max_tokens=max_tokens)
        output = generation.text
        lowered = output.casefold()
        missing = [term for term in case.required_terms if term.casefold() not in lowered]
        forbidden = [term for term in case.forbidden_terms if term.casefold() in lowered]
        passed = not missing and not forbidden
        if passed:
            passed_count += 1
        if case.critical and not passed:
            critical_passed = False
        results.append({
            "case_id": case.case_id, "passed": passed, "critical": case.critical,
            "missing_required_terms": missing, "present_forbidden_terms": forbidden,
            "output": output,
        })
    return {
        "score": passed_count / len(case_list),
        "passed_cases": passed_count,
        "total_cases": len(case_list),
        "critical_passed": critical_passed,
        "results": results,
        "evaluation_method": "case-insensitive exact-term regression",
        "network_required": False,
        "limitations": [
            "Lexical checks do not measure semantic correctness.",
            "A human-reviewed benchmark is required before commercial autonomy.",
        ],
    }
