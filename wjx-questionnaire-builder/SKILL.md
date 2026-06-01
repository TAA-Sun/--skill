---
name: wjx-questionnaire-builder
description: Build WJX/问卷星 questionnaire drafts from semi-structured Word `.docx` files. Use when a user provides or asks to create a Word questionnaire draft, parse survey questions, validate common WJX question types, render a review preview, generate WJX import text, or create a WJX draft through the official `wjx-cli`/wjx-ai-kit flow after human confirmation.
---

# WJX Questionnaire Builder

## Overview

Use this skill to turn a semi-structured Word questionnaire into a reviewable WJX/问卷星 draft. The safe default is: parse `.docx` -> validate -> render review -> ask for confirmation -> create a draft or provide import text.

Never publish a survey by default. Never write API keys, login credentials, or tokens into files, logs, examples, or command history.

## Standard Workflow

1. Read `references/wjx-question-format.md` when the input format, supported types, or examples matter.
2. Parse the Word file:

   ```bash
   python scripts/parse_docx.py input.docx --out questionnaire.json
   ```

3. Validate the parsed JSON:

   ```bash
   python scripts/validate_questionnaire.py questionnaire.json --out validation.json
   ```

   Stop if validation reports errors. Show the user the exact questions to fix.

4. Render the review package:

   ```bash
   python scripts/render_review.py questionnaire.json --validation validation.json --out review.md --bulk-out wjx-import.txt
   ```

   Ask the user to confirm the review before creating anything in WJX.

5. After explicit confirmation, create a draft through the official CLI if available:

   ```bash
   python scripts/create_wjx_draft.py questionnaire.json --create
   ```

   The script prompts for the WJX API key at runtime if needed and passes it only through the child process environment.

6. If `wjx-cli` is unavailable or creation fails, give the user `wjx-import.txt` and instruct them to paste it into WJX's import/create-by-text flow.

## Supported Input

Support the common survey set in v1:

- `[单选][必答] 题干`
- `[多选][可选][最多3项] 题干`
- `[填空][短文本] 题干`
- `[量表][1-5] 题干`
- `[矩阵量表][1-5] 题干`
- `[说明] 段落文字`

Options can be written as `A. 选项`, `- 选项`, or a simple Word table. Matrix questions can use `行：...` and `列：...`, bullet lists under those labels, or a Word table whose first row contains column labels and first column contains row labels.

Unsupported in v1: exam scoring, correct answers, file upload, sorting, NPS-specific semantics, complex display logic, quota logic, and automatic publication.

## Creation Route

Prefer the official WJX AI kit/CLI route. Public WJX documentation describes `wjx-cli`, `wjx survey create-by-text`, and the recommended `wjx survey create-by-json`/MCP `create_survey_by_json` path. Because exact JSONL schemas can change, this skill produces a conservative WJX text import artifact and uses `wjx survey create-by-text` for automated creation unless the operator updates the script after checking the current official reference resources.

Credential handling:

- Prefer runtime prompt or caller-provided environment variables.
- Use `WJX_API_KEY`, `WJX_BASE_URL`, and `WJX_CORP_ID` only inside the subprocess environment.
- Do not run `wjx init` from this skill unless the user explicitly asks to persist CLI configuration.

## Assets

- `assets/templates/semistructured-questionnaire.docx`: starting template for users.
- `assets/examples/customer-satisfaction.docx`: valid smoke-test questionnaire.
- `assets/examples/invalid-missing-options.docx`: invalid fixture for validation checks.

## Failure Handling

- If parsing misses a question, inspect the Word source and convert that block to the semi-structured format in the reference.
- If validation fails, do not create a WJX draft.
- If WJX creation fails, return the generated import text and the sanitized CLI stderr/stdout summary. Never echo credentials.
- If the user asks to publish, first create a draft, then ask for a separate explicit confirmation before publication.
