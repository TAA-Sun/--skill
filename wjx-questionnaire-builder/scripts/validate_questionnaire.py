#!/usr/bin/env python3
"""Validate normalized questionnaire JSON produced by parse_docx.py."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


SUPPORTED_TYPES = {
    "single_choice",
    "multiple_choice",
    "text",
    "scale",
    "matrix_scale",
    "description",
}

KNOWN_TAG_RE = re.compile(
    r"^(单选题?|多选题?|填空题?|短文本|长文本|量表题?|评分|矩阵|矩阵量表题?|说明|段落|描述|必答|可选|非必答|最多\d+项?|\d+\s*(?:-|~|到|至)\s*\d+)$"
)


def validate(survey: dict[str, Any]) -> dict[str, Any]:
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    if not str(survey.get("title", "")).strip():
        errors.append(issue("survey", "missing_title", "Questionnaire title is missing."))

    questions = survey.get("questions", [])
    if not questions:
        errors.append(issue("survey", "missing_questions", "No questions were parsed."))

    seen_numbers: set[int] = set()
    for idx, q in enumerate(questions, start=1):
        ref = q.get("id") or f"q{idx}"
        qtype = q.get("type")
        title = str(q.get("title", "")).strip()

        number = q.get("number")
        if isinstance(number, int):
            if number in seen_numbers:
                errors.append(issue(ref, "duplicate_number", f"Duplicate question number: {number}."))
            seen_numbers.add(number)

        if qtype not in SUPPORTED_TYPES:
            errors.append(issue(ref, "unsupported_type", f"Unsupported question type: {qtype}."))

        if not title:
            errors.append(issue(ref, "missing_title", "Question title is empty."))

        for tag in q.get("tags", []):
            if not KNOWN_TAG_RE.match(str(tag).strip()):
                warnings.append(issue(ref, "unknown_tag", f"Unknown tag: {tag}."))

        if qtype in {"single_choice", "multiple_choice"}:
            options = q.get("options", [])
            if len(options) < 2:
                errors.append(issue(ref, "missing_options", "Choice questions need at least two options."))
            if len(options) != len(set(options)):
                warnings.append(issue(ref, "duplicate_options", "Duplicate options were found."))

        if qtype == "multiple_choice" and q.get("max_selections"):
            max_selections = q["max_selections"]
            if max_selections < 1:
                errors.append(issue(ref, "invalid_max_selections", "最多N项 must be at least 1."))
            if q.get("options") and max_selections > len(q["options"]):
                warnings.append(issue(ref, "max_exceeds_options", "最多N项 is greater than the option count."))

        if qtype == "scale":
            check_scale(q, ref, errors)

        if qtype == "matrix_scale":
            check_scale(q, ref, errors)
            if len(q.get("rows", [])) < 1:
                errors.append(issue(ref, "missing_matrix_rows", "Matrix scale question needs row labels."))
            if len(q.get("columns", [])) < 2:
                errors.append(issue(ref, "missing_matrix_columns", "Matrix scale question needs at least two column labels."))

    return {
        "valid": not errors,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def check_scale(q: dict[str, Any], ref: str, errors: list[dict[str, Any]]) -> None:
    scale = q.get("scale")
    if not isinstance(scale, dict):
        errors.append(issue(ref, "missing_scale", "Scale question needs a numeric range tag such as [1-5]."))
        return
    low = scale.get("min")
    high = scale.get("max")
    if not isinstance(low, int) or not isinstance(high, int) or low >= high:
        errors.append(issue(ref, "invalid_scale", "Scale range must have min < max."))


def issue(ref: str, code: str, message: str) -> dict[str, Any]:
    return {"ref": ref, "code": code, "message": message}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Questionnaire JSON")
    parser.add_argument("--out", type=Path, help="Validation report JSON")
    parser.add_argument("--no-fail", action="store_true", help="Always return exit code 0")
    args = parser.parse_args()

    survey = json.loads(args.input.read_text(encoding="utf-8"))
    report = validate(survey)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0 if args.no_fail or report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
