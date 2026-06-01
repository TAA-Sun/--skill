#!/usr/bin/env python3
"""Parse a semi-structured Word questionnaire into normalized JSON."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentObject
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph


TYPE_ALIASES = {
    "单选": "single_choice",
    "单选题": "single_choice",
    "多选": "multiple_choice",
    "多选题": "multiple_choice",
    "填空": "text",
    "填空题": "text",
    "短文本": "text",
    "长文本": "text",
    "量表": "scale",
    "量表题": "scale",
    "评分": "scale",
    "矩阵": "matrix_scale",
    "矩阵量表": "matrix_scale",
    "矩阵量表题": "matrix_scale",
    "说明": "description",
    "段落": "description",
    "描述": "description",
}

OPTION_RE = re.compile(r"^\s*(?:[A-ZＡ-Ｚ]\s*[\.、\)]|[-*•·])\s*(.+?)\s*$")
ROW_RE = re.compile(r"^\s*(?:行|行项|矩阵行|rows?)\s*[:：]\s*(.+?)\s*$", re.I)
COL_RE = re.compile(r"^\s*(?:列|列项|矩阵列|cols?|columns?)\s*[:：]\s*(.+?)\s*$", re.I)
MAX_RE = re.compile(r"最多\s*(\d+)\s*项?")
SCALE_RE = re.compile(r"(\d+)\s*(?:-|~|到|至)\s*(\d+)")
PREFIX_NUMBER_RE = re.compile(r"^\s*(?:第\s*)?(\d+)\s*[\.、．\)]\s*(.+)$")


def iter_blocks(doc: DocumentObject):
    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield "paragraph", Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield "table", Table(child, doc)


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def split_items(value: str) -> list[str]:
    raw = re.split(r"[；;|]|\s{2,}", value)
    items: list[str] = []
    for part in raw:
        for subpart in re.split(r"(?<!\d)[、，,](?!\d)", part):
            item = clean_text(subpart)
            if item:
                items.append(item)
    return items


def parse_tags(text: str) -> tuple[int | None, list[str], str] | None:
    text = clean_text(text)
    if not text:
        return None

    number = None
    number_match = PREFIX_NUMBER_RE.match(text)
    if number_match:
        number = int(number_match.group(1))
        text = clean_text(number_match.group(2))

    tags = [clean_text(tag) for tag in re.findall(r"\[([^\]]+)\]", text)]
    if not tags:
        return None

    prompt = clean_text(re.sub(r"\[[^\]]+\]", "", text))
    return number, tags, prompt


def question_from_line(text: str, index: int) -> dict[str, Any] | None:
    parsed = parse_tags(text)
    if not parsed:
        return None

    number, tags, prompt = parsed
    qtype = None
    for tag in tags:
        if tag in TYPE_ALIASES:
            qtype = TYPE_ALIASES[tag]
            break

    if not qtype:
        qtype = "unknown"

    required = True
    if "可选" in tags or "非必答" in tags:
        required = False
    if "必答" in tags:
        required = True

    question: dict[str, Any] = {
        "id": f"q{index}",
        "number": number,
        "type": qtype,
        "title": prompt,
        "required": required,
        "tags": tags,
        "options": [],
        "rows": [],
        "columns": [],
        "help_text": "",
        "source": {"line": text},
    }

    for tag in tags:
        max_match = MAX_RE.search(tag)
        if max_match:
            question["max_selections"] = int(max_match.group(1))

        scale_match = SCALE_RE.search(tag)
        if scale_match:
            start, end = int(scale_match.group(1)), int(scale_match.group(2))
            question["scale"] = {"min": min(start, end), "max": max(start, end)}

    return question


def apply_table(question: dict[str, Any], rows: list[list[str]]) -> None:
    cleaned_rows = [[clean_text(cell) for cell in row] for row in rows]
    cleaned_rows = [row for row in cleaned_rows if any(row)]
    if not cleaned_rows:
        return

    if question["type"] == "matrix_scale" and len(cleaned_rows) >= 2 and len(cleaned_rows[0]) >= 2:
        header = cleaned_rows[0]
        question["columns"] = [cell for cell in header[1:] if cell]
        question["rows"] = [row[0] for row in cleaned_rows[1:] if row and row[0]]
        return

    if question["type"] in {"single_choice", "multiple_choice"}:
        for row in cleaned_rows:
            first = next((cell for cell in row if cell), "")
            if first:
                question["options"].append(first)


def parse_docx(input_path: Path) -> dict[str, Any]:
    doc = Document(str(input_path))
    title = ""
    description_parts: list[str] = []
    questions: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for kind, block in iter_blocks(doc):
        if kind == "paragraph":
            text = clean_text(block.text)
            if not text:
                continue

            new_question = question_from_line(text, len(questions) + 1)
            if new_question:
                questions.append(new_question)
                current = new_question
                continue

            if current is None:
                if not title:
                    title = text
                else:
                    description_parts.append(text)
                continue

            option_match = OPTION_RE.match(text)
            row_match = ROW_RE.match(text)
            col_match = COL_RE.match(text)
            scale_match = SCALE_RE.search(text)

            if row_match:
                current["rows"].extend(split_items(row_match.group(1)))
            elif col_match:
                current["columns"].extend(split_items(col_match.group(1)))
            elif option_match:
                current["options"].append(clean_text(option_match.group(1)))
            elif current["type"] == "scale" and scale_match and "scale" not in current:
                start, end = int(scale_match.group(1)), int(scale_match.group(2))
                current["scale"] = {"min": min(start, end), "max": max(start, end)}
            elif current["type"] == "description":
                current["title"] = clean_text(f"{current['title']} {text}")
            else:
                current["help_text"] = clean_text(f"{current.get('help_text', '')} {text}")

        elif kind == "table":
            rows = [[cell.text for cell in row.cells] for row in block.rows]
            if current is not None:
                apply_table(current, rows)

    for idx, question in enumerate(questions, start=1):
        question["number"] = question["number"] or idx
        question["options"] = dedupe(question.get("options", []))
        question["rows"] = dedupe(question.get("rows", []))
        question["columns"] = dedupe(question.get("columns", []))

    return {
        "schema_version": "1.0",
        "source_file": str(input_path),
        "title": title or input_path.stem,
        "description": "\n".join(description_parts),
        "questions": questions,
    }


def dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        item = clean_text(item)
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input .docx file")
    parser.add_argument("--out", type=Path, help="Output JSON file")
    args = parser.parse_args()

    survey = parse_docx(args.input)
    payload = json.dumps(survey, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
