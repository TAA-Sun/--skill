#!/usr/bin/env python3
"""Generate template and example DOCX assets for this skill."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.shared import Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "assets" / "templates"
EXAMPLE_DIR = ROOT / "assets" / "examples"


def set_base_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal.font.size = Pt(10.5)
    for name in ("Heading 1", "Heading 2"):
        style = styles[name]
        style.font.name = "Microsoft YaHei"
        style.font.color.rgb = RGBColor(31, 78, 121)


def add_intro(doc: Document, title: str, description: str) -> None:
    doc.add_heading(title, level=1)
    doc.add_paragraph(description)
    doc.add_paragraph("请按下面的半结构化标记填写。创建问卷前会先生成复核稿，确认后才创建问卷星草稿。")


def add_common_questions(doc: Document) -> None:
    doc.add_heading("题目示例", level=2)
    doc.add_paragraph("[单选][必答] 您的主要购买渠道是？")
    for line in ("A. 线上商城", "B. 线下门店", "C. 朋友推荐", "D. 其他"):
        doc.add_paragraph(line)

    doc.add_paragraph("[多选][可选][最多3项] 您选择产品时最关注哪些因素？")
    for line in ("- 产品质量", "- 服务态度", "- 价格", "- 品牌口碑", "- 售后保障"):
        doc.add_paragraph(line)

    doc.add_paragraph("[填空][短文本] 您所在的城市是？")
    doc.add_paragraph("[量表][1-5][必答] 您对整体体验的满意程度是？")

    doc.add_paragraph("[矩阵量表][1-5][必答] 请评价以下服务维度")
    table = doc.add_table(rows=4, cols=6)
    table.style = "Table Grid"
    cells = table.rows[0].cells
    for idx, value in enumerate(("维度", "非常不满意", "不满意", "一般", "满意", "非常满意")):
        cells[idx].text = value
    for row_idx, value in enumerate(("产品质量", "服务态度", "响应速度"), start=1):
        table.rows[row_idx].cells[0].text = value

    doc.add_paragraph("[说明] 感谢您的反馈，所有数据仅用于改进产品与服务。")


def build_template() -> None:
    doc = Document()
    set_base_styles(doc)
    add_intro(doc, "半结构化问卷模板", "第一段作为问卷标题；题目前的段落作为问卷说明。")
    add_common_questions(doc)
    doc.save(TEMPLATE_DIR / "semistructured-questionnaire.docx")


def build_valid_example() -> None:
    doc = Document()
    set_base_styles(doc)
    add_intro(doc, "客户满意度调研", "本问卷用于了解客户对近期服务体验的评价，预计用时 3 分钟。")
    add_common_questions(doc)
    doc.save(EXAMPLE_DIR / "customer-satisfaction.docx")


def build_invalid_example() -> None:
    doc = Document()
    set_base_styles(doc)
    doc.add_heading("异常问卷示例", level=1)
    doc.add_paragraph("这个文件用于测试校验失败路径。")
    doc.add_paragraph("[单选][必答] 这道单选题缺少选项")
    doc.add_paragraph("[矩阵量表][1-5] 这道矩阵题缺少行列")
    doc.add_paragraph("[未知题型] 这道题的题型不支持")
    doc.save(EXAMPLE_DIR / "invalid-missing-options.docx")


def main() -> int:
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    EXAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    build_template()
    build_valid_example()
    build_invalid_example()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
