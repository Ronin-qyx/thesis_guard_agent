from pathlib import Path

from gradcheck_agent.orchestrator import ThesisGuardOrchestrator


def test_sample_project_runs():
    root = Path(__file__).resolve().parents[1]
    report = ThesisGuardOrchestrator().analyze(
        root / "examples" / "sample_fastapi_project",
        root / "examples" / "sample_thesis.md",
    )
    assert report.code_profile.files_count > 0
    assert "XGBoost" in report.code_profile.algorithms
    assert report.markdown.startswith("# ThesisGuard Agent")
