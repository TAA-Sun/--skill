#!/usr/bin/env python3
"""Create a WJX draft through wjx-cli or emit fallback import text."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from render_review import render_wjx_text  # noqa: E402


def redact(value: str, secret: str | None) -> str:
    if not secret:
        return value
    return value.replace(secret, "[REDACTED]")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Questionnaire JSON")
    parser.add_argument("--text-out", type=Path, help="Where to write WJX import text")
    parser.add_argument("--create", action="store_true", help="Call wjx-cli to create a draft")
    parser.add_argument("--publish", action="store_true", help="Publish after creation; requires explicit user confirmation")
    parser.add_argument("--api-key", help="WJX API key. Prefer prompt/env over command history.")
    parser.add_argument("--base-url", help="Private deployment base URL")
    parser.add_argument("--corp-id", help="WJX enterprise corp id")
    parser.add_argument("--wjx-bin", default="wjx", help="wjx-cli executable name/path")
    parser.add_argument("--out", type=Path, help="JSON result output")
    args = parser.parse_args()

    survey = json.loads(args.input.read_text(encoding="utf-8"))
    text_out = args.text_out or args.input.with_suffix(".wjx-import.txt")
    text_out.write_text(render_wjx_text(survey), encoding="utf-8")

    result = {
        "created": False,
        "text_import_file": str(text_out),
        "message": "WJX import text generated. Creation was not requested.",
    }

    if args.publish:
        print("Refusing to publish by default. Re-run only after a separate explicit publication confirmation.", file=sys.stderr)
        return 2

    if args.create:
        candidate_bins = [
            args.wjx_bin,
            r"D:\apps\wjx-cli\wjx.cmd",
            r"D:\apps\wjx-cli\wjx.ps1",
        ]
        wjx_bin = None
        for candidate in candidate_bins:
            found = shutil.which(candidate) or (candidate if Path(candidate).exists() else None)
            if found:
                wjx_bin = found
                break
        if not wjx_bin:
            result["message"] = "wjx-cli was not found. Install it or place it at D:\\apps\\wjx-cli\\wjx.cmd, or paste the import text into WJX manually."
        else:
            api_key = args.api_key or os.environ.get("WJX_API_KEY")
            if not api_key:
                api_key = getpass.getpass("WJX API Key (input hidden, not stored): ")

            env = os.environ.copy()
            env["WJX_API_KEY"] = api_key
            if args.base_url:
                env["WJX_BASE_URL"] = args.base_url
            if args.corp_id:
                env["WJX_CORP_ID"] = args.corp_id

            command = [wjx_bin, "survey", "create-by-text", "--file", str(text_out)]
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                check=False,
            )
            stdout = redact((completed.stdout or "")[-4000:], api_key)
            stderr = redact((completed.stderr or "")[-4000:], api_key)
            combined = f"{stdout}\n{stderr}"
            cli_reported_error = any(marker in combined for marker in ('"error":true', "API_ERROR", "ApiKey无效", "ApiKey鏃犳晥"))
            created = completed.returncode == 0 and not cli_reported_error
            result.update(
                {
                    "created": created,
                    "returncode": completed.returncode,
                    "command": "wjx survey create-by-text --file <generated-import-text>",
                    "stdout": stdout,
                    "stderr": stderr,
                    "message": "WJX draft created." if created else "wjx-cli failed; use the generated import text as fallback.",
                }
            )

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0 if result.get("created") or not args.create else 1


if __name__ == "__main__":
    raise SystemExit(main())
