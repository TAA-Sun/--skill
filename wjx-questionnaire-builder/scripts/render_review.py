#!/usr/bin/env python3
"""Render a human review file and WJX text import file from questionnaire JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


TYPE_LABELS = {
    "single_choice": "单选题",
    "multiple_choice": "多选题",
    "text": "填空题",
    "scale": "量表题",
    "matrix_scale": "矩阵量表题",
    "description": "说明",
    "unknown": "未知题型",
}


def render_markdown(survey: dict[str, Any], validation: dict[str, Any] | None = None) -> str:
    lines = [
        f"# {survey.get('title', '').strip() or '未命名问卷'}",
        "",
    ]
    if survey.get("description"):
        lines.extend([str(survey["description"]).strip(), ""])

    if validation:
        status = "通过" if validation.get("valid") else "未通过"
        lines.extend([
            f"## 校验结果：{status}",
            "",
            f"- 错误：{validation.get('error_count', 0)}",
            f"- 警告：{validation.get('warning_count', 0)}",
            "",
        ])
        for group_name in ("errors", "warnings"):
            items = validation.get(group_name, [])
            if items:
                lines.append(f"### {group_name}")
                for item in items:
                    lines.append(f"- `{item['ref']}` `{item['code']}`：{item['message']}")
                lines.append("")

    lines.extend(["## 题目预览", ""])
    for idx, q in enumerate(survey.get("questions", []), start=1):
        label = TYPE_LABELS.get(q.get("type"), q.get("type", "未知题型"))
        required = "必答" if q.get("required", True) else "可选"
        title = q.get("title", "").strip()
        lines.append(f"### {idx}. [{label}][{required}] {title}")
        if q.get("help_text"):
            lines.append(f"> {q['help_text']}")
        if q.get("scale"):
            lines.append(f"- 量表范围：{q['scale']['min']} 到 {q['scale']['max']}")
        if q.get("max_selections"):
            lines.append(f"- 最多选择：{q['max_selections']} 项")
        for option in q.get("options", []):
            lines.append(f"- {option}")
        if q.get("rows"):
            lines.append(f"- 行：{'；'.join(q['rows'])}")
        if q.get("columns"):
            lines.append(f"- 列：{'；'.join(q['columns'])}")
        lines.append("")

    lines.extend([
        "## 创建前确认",
        "",
        "确认以上题目、题型、必答状态、选项、矩阵行列都正确后，再创建问卷星草稿。默认不要发布问卷。",
        "",
    ])
    return "\n".join(lines)


def render_wjx_text(survey: dict[str, Any]) -> str:
    lines = [survey.get("title", "").strip() or "未命名问卷"]
    if survey.get("description"):
        lines.extend(["", str(survey["description"]).strip()])
    lines.append("")

    for idx, q in enumerate(survey.get("questions", []), start=1):
        title = q.get("title", "").strip()
        qtype = q.get("type")
        label = TYPE_LABELS.get(qtype, "填空题")
        if qtype == "description":
            lines.append(f"{title}")
            lines.append("")
            continue

        lines.append(f"{idx}. {title}[{label}]")
        if qtype == "scale" and q.get("scale"):
            lines.append(f"{q['scale']['min']}~{q['scale']['max']}")
        elif qtype in {"single_choice", "multiple_choice"}:
            for option_idx, option in enumerate(q.get("options", [])):
                lines.append(f"{chr(65 + option_idx)}. {option}")
        elif qtype == "matrix_scale":
            if q.get("rows"):
                lines.append("行：")
                for row in q["rows"]:
                    lines.append(f"- {row}")
            if q.get("columns"):
                lines.append("列：")
                for col in q["columns"]:
                    lines.append(f"- {col}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Questionnaire JSON")
    parser.add_argument("--validation", type=Path, help="Optional validation report JSON")
    parser.add_argument("--out", type=Path, required=True, help="Review Markdown output")
    parser.add_argument("--bulk-out", type=Path, help="WJX text import output")
    args = parser.parse_args()

    survey = json.loads(args.input.read_text(encoding="utf-8"))
    validation = None
    if args.validation and args.validation.exists():
        validation = json.loads(args.validation.read_text(encoding="utf-8"))

    args.out.write_text(render_markdown(survey, validation), encoding="utf-8")
    if args.bulk_out:
        args.bulk_out.write_text(render_wjx_text(survey), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
