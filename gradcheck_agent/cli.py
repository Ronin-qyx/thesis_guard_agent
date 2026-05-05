from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from gradcheck_agent.orchestrator import ThesisGuardOrchestrator

console = Console()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ThesisGuard Agent CLI")
    parser.add_argument("--project", required=True, help="Project directory to scan")
    parser.add_argument("--thesis", default=None, help="Optional thesis file: docx/pdf/md/txt")
    parser.add_argument("--out", default="reports/analysis_report.md", help="Markdown report output path")
    parser.add_argument("--json", default=None, help="Optional JSON output path")
    parser.add_argument("--max-file-size-kb", type=int, default=512, help="Skip files larger than this size")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    orchestrator = ThesisGuardOrchestrator()
    report = orchestrator.analyze(args.project, args.thesis, max_file_size_kb=args.max_file_size_kb)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report.markdown, encoding="utf-8")

    if args.json:
        json_path = Path(args.json)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    console.print(Panel.fit("ThesisGuard Agent 分析完成"))
    console.print(f"报告路径: [bold]{out_path}[/bold]")
    console.print(f"严重问题: {len(report.errors())}；提醒项: {len(report.warnings())}；Token估算: {report.token_estimate}")


if __name__ == "__main__":
    main()
