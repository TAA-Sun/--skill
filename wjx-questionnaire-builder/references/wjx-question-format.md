# WJX Semi-Structured Questionnaire Format

## Purpose

Use this format when a user wants to write a questionnaire naturally in Word while keeping enough structure for reliable parsing and WJX draft creation.

## Required Question Markers

Put one marker line at the start of each question block. The marker can include the question type, requiredness, and simple constraints:

```text
[单选][必答] 您的主要购买渠道是？
[多选][可选][最多3项] 您关注哪些产品因素？
[填空][短文本] 您所在的城市是？
[量表][1-5] 您对整体体验的满意程度是？
[矩阵量表][1-5] 请评价以下服务维度
[说明] 本问卷仅用于内部研究，预计用时 3 分钟。
```

Supported type tags:

- `单选`, `单选题`
- `多选`, `多选题`
- `填空`, `填空题`, `短文本`, `长文本`
- `量表`, `量表题`, `评分`
- `矩阵量表`, `矩阵量表题`, `矩阵`
- `说明`, `段落`, `描述`

Supported metadata tags:

- `必答` or `可选`
- `最多N项` for multiple choice
- `1-5`, `0~10`, or similar numeric scale ranges

## Options

Write single-choice and multiple-choice options below the marker line:

```text
[单选][必答] 您的职业类型是？
A. 学生
B. 企业员工
C. 自由职业者
D. 其他
```

The parser also accepts bullet options:

```text
[多选][可选][最多2项] 您通过哪些渠道了解我们？
- 微信公众号
- 朋友推荐
- 线下活动
- 搜索引擎
```

Simple Word tables are accepted for options when the first non-empty cell in each row is the option text.

## Matrix Questions

Use explicit row and column labels:

```text
[矩阵量表][1-5][必答] 请评价以下维度
行：产品质量；服务态度；响应速度；性价比
列：非常不满意；不满意；一般；满意；非常满意
```

Or use a Word table:

| 维度 | 非常不满意 | 不满意 | 一般 | 满意 | 非常满意 |
| --- | --- | --- | --- | --- | --- |
| 产品质量 |  |  |  |  |  |
| 服务态度 |  |  |  |  |  |

## Recommended Document Layout

1. First non-empty paragraph: questionnaire title.
2. Optional paragraphs before the first marker: questionnaire description.
3. One question block per marker.
4. Avoid putting two different questions in the same paragraph.
5. Keep jump logic, scoring, and publication instructions outside the v1 input.

## WJX Creation Notes

The official WJX AI kit currently promotes `wjx-cli` as the CLI entry point. The documented setup uses `npm install -g wjx-cli`, runtime API keys, and commands such as:

```bash
wjx survey create-by-text --file survey.txt
wjx survey create-by-json --file survey.jsonl
```

This skill generates conservative text import output by default. Only publish with an explicit separate user confirmation.
