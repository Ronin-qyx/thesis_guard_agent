from __future__ import annotations

from pathlib import Path
from typing import Optional

from gradcheck_agent.agents.code_agent import CodeAnalysisAgent
from gradcheck_agent.agents.consistency_agent import ConsistencyAgent
from gradcheck_agent.agents.defense_agent import DefenseAgent
from gradcheck_agent.agents.report_agent import ReportAgent
from gradcheck_agent.agents.thesis_agent import ThesisReviewAgent
from gradcheck_agent.models import AnalysisInput, AnalysisReport
from gradcheck_agent.utils.text import estimate_tokens


class ThesisGuardOrchestrator:
    """Coordinate all agents in a deterministic workflow."""

    def __init__(self) -> None:
        self.code_agent = CodeAnalysisAgent()
        self.thesis_agent = ThesisReviewAgent()
        self.consistency_agent = ConsistencyAgent()
        self.defense_agent = DefenseAgent()
        self.report_agent = ReportAgent()

    def analyze(self, project_path: str | Path, thesis_path: Optional[str | Path] = None, max_file_size_kb: int = 512) -> AnalysisReport:
        data = AnalysisInput(
            project_path=Path(project_path),
            thesis_path=Path(thesis_path) if thesis_path else None,
            max_file_size_kb=max_file_size_kb,
        )
        code_profile = self.code_agent.run(data)
        thesis_profile = self.thesis_agent.run(data)
        findings = self.consistency_agent.run((code_profile, thesis_profile))
        defense_questions = self.defense_agent.run((code_profile, thesis_profile, findings))
        markdown = self.report_agent.run((code_profile, thesis_profile, findings, defense_questions))
        token_estimate = estimate_tokens(markdown)
        return AnalysisReport(
            code_profile=code_profile,
            thesis_profile=thesis_profile,
            findings=findings,
            defense_questions=defense_questions,
            markdown=markdown,
            token_estimate=token_estimate,
        )
