from __future__ import annotations

from typing import Optional

from gradcheck_agent.agents.base import BaseAgent
from gradcheck_agent.models import AnalysisInput, ThesisProfile
from gradcheck_agent.parsers.document_parser import parse_thesis


class ThesisReviewAgent(BaseAgent[AnalysisInput, Optional[ThesisProfile]]):
    """Parse thesis document and extract claims for later checking."""

    name = "thesis-review-agent"

    def run(self, data: AnalysisInput) -> Optional[ThesisProfile]:
        if not data.thesis_path:
            return None
        return parse_thesis(data.thesis_path)
