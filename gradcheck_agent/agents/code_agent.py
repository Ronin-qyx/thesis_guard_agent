from __future__ import annotations

from gradcheck_agent.agents.base import BaseAgent
from gradcheck_agent.models import AnalysisInput, CodeProfile
from gradcheck_agent.parsers.code_parser import scan_project


class CodeAnalysisAgent(BaseAgent[AnalysisInput, CodeProfile]):
    """Scan project source code and build a compact project profile."""

    name = "code-analysis-agent"

    def run(self, data: AnalysisInput) -> CodeProfile:
        return scan_project(data.project_path, max_file_size_kb=data.max_file_size_kb)
