from types import SimpleNamespace

from app.services import workflow_service


def test_run_multi_agent_workflow_success(monkeypatch) -> None:
    class FakeRegistry:
        def __init__(self) -> None:
            self.calls = 0

        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def configured_providers(self):
            return {"openai": "fake-model"}

        def _model_for(self, provider):
            return "fake-model"

        def generate(self, provider, system_prompt, user_prompt, model_override=None):
            self.calls += 1
            if self.calls == 1:
                content = """## Candidate Capability Profile
- Profile
## Role Fit Decision
Overall fit: Moderate
## Match Scoring Breakdown
Score: 72/100
## Critical Skill Gaps
- Gap A
## Targeted Improvement Suggestions
- Suggestion A
## Executive Summary
Summary text
"""
            elif self.calls == 2:
                content = """## Planning Context
Context
## Portfolio Strategy
Strategy
## Project 1 Specification
Project 1 details
## Project 2 Specification
Project 2 details
## Project 3 Specification
Project 3 details
## Gap Coverage Matrix
Coverage
## Execution Assumptions
Assumptions
"""
            elif self.calls == 3:
                content = """## Program Overview
Overview
## Project 1 Delivery Report
Delivery 1
## Project 2 Delivery Report
Delivery 2
## Project 3 Delivery Report
Delivery 3
## Cross-Project Impact
Impact
## Resume-Ready Experience Bullets
- Bullet
## Interview Talking Highlights
- Highlight
"""
            else:
                content = """## Tailoring Strategy
Tailoring
## Final Resume Text
Resume text block
## Final Resume HTML
<!doctype html>
<html><body><h1>Resume</h1></body></html>
## Consistency Checks
- Checked
"""
            return SimpleNamespace(provider=provider, model="fake-model", content=content)

    monkeypatch.setattr(workflow_service, "LLMClientRegistry", FakeRegistry)

    result = workflow_service.run_multi_agent_workflow(
        resume_text="Experienced backend engineer with API and SQL experience.",
        job_description="Need backend system design and reliability skills.",
        html_template_resume="<html><body>{{RESUME_CONTENT}}</body></html>",
        providers=["openai"],
    )

    assert result.workflow_version == "jobwinner.multi_agent.v1"
    assert result.provider == "openai"
    assert result.model == "fake-model"
    assert "Candidate Capability Profile" in result.gap_report
    assert "Project 1 Specification" in result.pro_report
    assert "Project 1 Delivery Report" in result.repo_report
    assert "Resume text block" in result.final_resume_text
    assert "<html>" in result.final_resume_html
    assert "gap_agent" in result.raw_agent_outputs


def test_run_multi_agent_workflow_empty_output(monkeypatch) -> None:
    class FakeRegistry:
        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def configured_providers(self):
            return {"openai": "fake-model"}

        def _model_for(self, provider):
            return "fake-model"

        def generate(self, provider, system_prompt, user_prompt, model_override=None):
            return SimpleNamespace(provider=provider, model="fake-model", content="")

    monkeypatch.setattr(workflow_service, "LLMClientRegistry", FakeRegistry)

    try:
        workflow_service.run_multi_agent_workflow(
            resume_text="Experienced backend engineer with API and SQL experience.",
            job_description="Need backend system design and reliability skills.",
            html_template_resume=None,
            providers=["openai"],
        )
    except ValueError as exc:
        assert "failed to produce usable content" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty agent output.")
