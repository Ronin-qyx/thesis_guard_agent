from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from gradcheck_agent.agents.base import BaseAgent
from gradcheck_agent.models import AgentFinding, CodeProfile, Evidence, ThesisProfile
from gradcheck_agent.utils.text import estimate_tokens


class ReportAgent(BaseAgent[tuple[CodeProfile, Optional[ThesisProfile], List[AgentFinding], List[str]], str]):
    """Build a markdown report from all agent outputs."""

    name = "report-agent"

    def run(self, data: tuple[CodeProfile, Optional[ThesisProfile], List[AgentFinding], List[str]]) -> str:
        code, thesis, findings, defense_questions = data
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines: List[str] = []
        lines.append("# ThesisGuard Agent 验收报告")
        lines.append("")
        lines.append(f"生成时间：{now}")
        lines.append("")
        lines.append("## 1. 项目概况")
        lines.append("")
        lines.append(f"- 项目路径：`{code.root}`")
        lines.append(f"- 扫描文件数：{code.files_count}")
        lines.append(f"- 代码文件数：{code.code_files_count}")
        lines.append(f"- 语言分布：{self._join_map(code.languages)}")
        lines.append(f"- 主要技术栈：{self._join(code.frameworks)}")
        lines.append(f"- 识别到的算法/处理流程：{self._join(code.algorithms)}")
        lines.append("")

        lines.append("## 2. 代码扫描结果")
        lines.append("")
        lines.append("### 2.1 关键文件")
        lines.extend(self._bullet(code.key_files[:20], empty="未识别到明显关键文件"))
        lines.append("")
        lines.append("### 2.2 接口路由")
        lines.extend(self._bullet_evidence(code.endpoints[:30], empty="未识别到接口路由"))
        lines.append("")
        lines.append("### 2.3 数据库表或模型")
        lines.extend(self._bullet_evidence(code.db_tables[:30], empty="未识别到数据库表或 ORM 模型"))
        lines.append("")
        lines.append("### 2.4 测试文件")
        lines.extend(self._bullet(code.test_files, empty="未发现明显测试文件"))
        lines.append("")

        lines.append("## 3. 论文提取结果")
        lines.append("")
        if thesis:
            lines.append(f"- 文档路径：`{thesis.path}`")
            lines.append(f"- 标题/首行：{thesis.title or '未识别'}")
            lines.append(f"- 文本长度：{thesis.char_count} 字符")
            lines.append(f"- 论文提到的算法：{self._join(thesis.algorithms)}")
            lines.append(f"- 论文提到的技术栈：{self._join(thesis.frameworks)}")
            lines.append(f"- 评价指标：{self._join(thesis.metrics)}")
            lines.append(f"- 测试内容：{self._join(thesis.test_items)}")
            lines.append(f"- 图数量：{len(thesis.figures)}；表数量：{len(thesis.tables)}")
            if thesis.sections:
                lines.append("")
                lines.append("### 3.1 章节识别")
                lines.extend(self._bullet(thesis.sections[:20]))
        else:
            lines.append("未提供论文文档，因此无法提取论文内容。")
        lines.append("")

        lines.append("## 4. 一致性问题与修改建议")
        lines.append("")
        if not findings:
            lines.append("未发现明显问题。仍建议人工检查论文中的图表编号、截图清晰度和参考文献格式。")
        else:
            for idx, item in enumerate(findings, 1):
                badge = {"error": "严重", "warning": "提醒", "info": "信息"}.get(item.level, item.level)
                lines.append(f"### 4.{idx} [{badge}] {item.title}")
                lines.append("")
                lines.append(item.message)
                lines.append("")
                if item.evidence:
                    lines.append("证据：")
                    lines.extend(self._bullet_evidence(item.evidence))
                    lines.append("")
                if item.suggestion:
                    lines.append(f"建议：{item.suggestion}")
                    lines.append("")

        lines.append("## 5. 答辩可能追问")
        lines.append("")
        lines.extend([f"{idx}. {q}" for idx, q in enumerate(defense_questions, 1)])
        lines.append("")

        report_text = "\n".join(lines)
        token_count = estimate_tokens(report_text)
        lines.append("## 6. Token 消耗估算")
        lines.append("")
        lines.append(f"本次报告文本约 {token_count} tokens。若接入大模型并读取完整论文与代码，实际消耗通常会高于该数值。")
        lines.append("")
        lines.append("---")
        lines.append("由 ThesisGuard Agent 自动生成。")
        return "\n".join(lines)

    def _join(self, values: List[str]) -> str:
        return "、".join(values) if values else "未识别"

    def _join_map(self, values: dict) -> str:
        if not values:
            return "未识别"
        return "、".join(f"{k}:{v}" for k, v in sorted(values.items()))

    def _bullet(self, values: List[str], empty: str = "无") -> List[str]:
        if not values:
            return [f"- {empty}"]
        return [f"- `{v}`" if "/" in v or "." in v else f"- {v}" for v in values]

    def _bullet_evidence(self, values: List[Evidence], empty: str = "无") -> List[str]:
        if not values:
            return [f"- {empty}"]
        return [f"- {e.to_markdown()}" for e in values]
