from types import SimpleNamespace

from app.services import resume_upgrade_service


def test_generate_resume_upgrade_success(monkeypatch) -> None:
    class FakeRegistry:
        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def generate(self, provider, system_prompt, user_prompt):
            payload = {
                "deep_analysis": {
                    "candidate_positioning": "Backend-focused engineer with strong API foundation.",
                    "top_gap_priorities": ["System design depth", "Observability"],
                    "experience_anchors": ["Built API services", "Worked with SQL"],
                    "project_strategy": "Use two focused production-style projects.",
                },
                "projects": [
                    {
                        "name": "Realtime Alerting Platform",
                        "narrative": "Built and shipped a real-time alerting service.",
                        "target_gaps": ["Observability"],
                        "goal": "Demonstrate monitoring and reliability ownership.",
                        "expected_effect": "Improve reliability and incident response speed.",
                        "technical_stack": ["Python", "FastAPI", "PostgreSQL", "Redis"],
                        "architecture": "Event-driven service with async worker pipeline.",
                        "implementation_details": ["Implemented async queue consumer", "Added idempotency controls"],
                        "delivery_plan": ["Week 1 MVP", "Week 2 hardening"],
                        "testing_and_observability": ["Integration tests", "Metrics and alert thresholds"],
                        "outcome_metrics": ["Reduced mean alert latency by 35%"],
                        "authenticity_guards": ["Built on existing Python/API background"],
                        "resume_bullets": ["Delivered a realtime alerting platform with measurable latency gains."],
                        "interview_talking_points": ["Trade-off: polling vs event-driven design"],
                    }
                ],
                "integration_summary": ["Added a projects section aligned with JD gaps."],
                "rewritten_resume": "Rewritten resume text",
            }
            return SimpleNamespace(provider="openai", model="fake-model", content=str(payload).replace("'", '"'))

    monkeypatch.setattr(resume_upgrade_service, "LLMClientRegistry", FakeRegistry)

    result = resume_upgrade_service.generate_resume_upgrade(
        resume_text="Resume baseline with backend API and SQL experience.",
        job_description="JD requiring system design and observability.",
        gap_summary="Need stronger observability and architecture depth.",
        providers=["openai"],
        num_projects=1,
    )
    assert result.provider == "openai"
    assert result.model == "fake-model"
    assert result.deep_analysis.top_gap_priorities
    assert len(result.projects) == 1
    assert "Rewritten resume text" in result.rewritten_resume


def test_generate_resume_upgrade_fallback(monkeypatch) -> None:
    class FakeRegistry:
        def resolve_provider_list(self, providers):
            return providers or ["openai"]

        def generate(self, provider, system_prompt, user_prompt):
            return SimpleNamespace(provider="openai", model="fake-model", content="not json")

    monkeypatch.setattr(resume_upgrade_service, "LLMClientRegistry", FakeRegistry)

    result = resume_upgrade_service.generate_resume_upgrade(
        resume_text="Existing resume baseline text with backend and API work.",
        job_description="Target JD for backend platform engineer.",
        gap_summary="Need stronger testing and observability.",
        providers=["openai"],
        num_projects=2,
    )
    assert len(result.projects) == 2
    assert "Projects (Targeted for Role Alignment)" in result.rewritten_resume
    assert result.integration_summary
