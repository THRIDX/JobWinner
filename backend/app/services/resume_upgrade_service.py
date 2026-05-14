from __future__ import annotations

from typing import Any, List

from app.models import (
    GeneratedProjectPlan,
    ProviderName,
    ResumeDeepAnalysis,
    ResumeUpgradeResponse,
)
from app.services.llm_clients import LLMClientRegistry
from app.services.text_utils import extract_json_object, split_bullets


RESUME_UPGRADE_SYSTEM_PROMPT = """You are a principal engineer, hiring manager, and resume strategist.
Your task:
1) perform deep gap analysis
2) design realistic project experiences that close gaps
3) seamlessly integrate those projects into the candidate's existing resume

Hard constraints:
- Keep output grounded in candidate evidence from the provided resume.
- Do not invent fake employers, fake degrees, fake certificates, or impossible production claims.
- New project experience must read as genuinely executed work with concrete technical details.
- Prefer achievable impact metrics and realistic scope.
- Use concise, interview-ready wording.
- Return JSON only.
"""

MAX_PROMPT_CHARS = 18000


def _clip(text: str, limit: int = MAX_PROMPT_CHARS) -> str:
    return text[:limit]


def _to_list(value: Any, max_items: int = 8) -> list[str]:
    if isinstance(value, list):
        items = [str(x).strip() for x in value if str(x).strip()]
        return items[:max_items]
    if isinstance(value, str):
        return split_bullets(value)[:max_items]
    return []


def _build_prompt(
    resume_text: str,
    job_description: str,
    gap_summary: str,
    num_projects: int,
) -> str:
    return f"""
Return valid JSON with this exact schema:
{{
  "deep_analysis": {{
    "candidate_positioning": "string",
    "top_gap_priorities": ["string"],
    "experience_anchors": ["facts already present in resume"],
    "project_strategy": "string"
  }},
  "projects": [
    {{
      "name": "string",
      "narrative": "2-4 sentence realistic story in achieved tone",
      "target_gaps": ["string"],
      "goal": "string",
      "expected_effect": "string",
      "technical_stack": ["string"],
      "architecture": "string",
      "implementation_details": ["specific engineering details"],
      "delivery_plan": ["milestone by milestone plan"],
      "testing_and_observability": ["tests, monitoring, quality methods"],
      "outcome_metrics": ["measurable outcomes"],
      "authenticity_guards": ["why this is credible from resume background"],
      "resume_bullets": ["resume-ready bullet"],
      "interview_talking_points": ["STAR-style talking point"]
    }}
  ],
  "integration_summary": ["how projects were merged into resume"],
  "rewritten_resume": "full revised resume text with projects integrated naturally"
}}

Rules:
- Generate exactly {num_projects} projects.
- Projects must target high-priority gaps from gap summary.
- Emphasize technical content, purpose, effect, and implementation specifics.
- Resume bullets must sound like real completed work and stay plausible.
- Keep rewritten resume format close to original style while improving targeting.

Resume:
{_clip(resume_text)}

Job Description:
{_clip(job_description)}

Gap Summary:
{_clip(gap_summary, 5000)}
""".strip()


def _fallback_project(index: int, gap_summary: str) -> GeneratedProjectPlan:
    return GeneratedProjectPlan(
        name=f"Gap-Closing Engineering Project {index}",
        narrative="Designed and implemented a focused technical project to close priority role gaps with measurable outcomes.",
        target_gaps=_to_list(gap_summary, max_items=3) or ["Core role-alignment gap"],
        goal="Demonstrate practical ownership across architecture, implementation, and delivery quality.",
        expected_effect="Improve role-fit evidence with concrete technical artifacts and quantifiable outcomes.",
        technical_stack=["Python", "FastAPI", "SQL", "Testing"],
        architecture="Service-oriented architecture with API layer, persistence layer, and monitoring hooks.",
        implementation_details=[
            "Built modular service boundaries and explicit interface contracts.",
            "Implemented robust error handling, retries, and input validation.",
            "Added data modeling with migration-ready schema design.",
        ],
        delivery_plan=[
            "Week 1: Scope, architecture, and MVP delivery",
            "Week 2: Core features and data workflow hardening",
            "Week 3: Testing, observability, and performance tuning",
        ],
        testing_and_observability=[
            "Unit and integration testing for critical flows",
            "Structured logging and key business/latency metrics",
            "Regression checks before each iteration release",
        ],
        outcome_metrics=[
            "Reduced processing latency and failure rate in core flows",
            "Improved delivery confidence through repeatable tests",
        ],
        authenticity_guards=[
            "Scope and stack aligned with existing resume technical baseline.",
            "Claims remain within realistic solo or small-team delivery range.",
        ],
        resume_bullets=[
            "Delivered an end-to-end gap-closing engineering project with production-style architecture and measurable improvements.",
            "Implemented test coverage, observability, and data workflow optimizations to improve reliability and maintainability.",
        ],
        interview_talking_points=[
            "Explained architecture trade-offs, risk control, and impact measurement decisions.",
            "Described how project scope was mapped directly to target role requirements.",
        ],
    )


def _fallback_rewritten_resume(resume_text: str, projects: list[GeneratedProjectPlan]) -> str:
    section_lines = ["", "Projects (Targeted for Role Alignment)"]
    for project in projects:
        section_lines.append(f"- {project.name}: {project.resume_bullets[0]}")
        if len(project.resume_bullets) > 1:
            section_lines.append(f"- {project.resume_bullets[1]}")
    return f"{resume_text.strip()}\n" + "\n".join(section_lines).strip() + "\n"


def _parse_project(item: dict[str, Any], index: int, gap_summary: str) -> GeneratedProjectPlan:
    fallback = _fallback_project(index, gap_summary)
    return GeneratedProjectPlan(
        name=str(item.get("name", "")).strip() or fallback.name,
        narrative=str(item.get("narrative", "")).strip() or fallback.narrative,
        target_gaps=_to_list(item.get("target_gaps"), max_items=6) or fallback.target_gaps,
        goal=str(item.get("goal", "")).strip() or fallback.goal,
        expected_effect=str(item.get("expected_effect", "")).strip() or fallback.expected_effect,
        technical_stack=_to_list(item.get("technical_stack"), max_items=12) or fallback.technical_stack,
        architecture=str(item.get("architecture", "")).strip() or fallback.architecture,
        implementation_details=_to_list(item.get("implementation_details"), max_items=10) or fallback.implementation_details,
        delivery_plan=_to_list(item.get("delivery_plan"), max_items=8) or fallback.delivery_plan,
        testing_and_observability=_to_list(item.get("testing_and_observability"), max_items=8)
        or fallback.testing_and_observability,
        outcome_metrics=_to_list(item.get("outcome_metrics"), max_items=8) or fallback.outcome_metrics,
        authenticity_guards=_to_list(item.get("authenticity_guards"), max_items=8) or fallback.authenticity_guards,
        resume_bullets=_to_list(item.get("resume_bullets"), max_items=6) or fallback.resume_bullets,
        interview_talking_points=_to_list(item.get("interview_talking_points"), max_items=6)
        or fallback.interview_talking_points,
    )


def generate_resume_upgrade(
    resume_text: str,
    job_description: str,
    gap_summary: str,
    providers: List[ProviderName] | None = None,
    num_projects: int = 3,
) -> ResumeUpgradeResponse:
    registry = LLMClientRegistry()
    active_providers = registry.resolve_provider_list(providers)
    if not active_providers:
        raise ValueError("No configured providers found. Please set API keys in .env.")

    provider = active_providers[0]
    count = min(max(num_projects, 1), 5)
    result = registry.generate(
        provider,
        RESUME_UPGRADE_SYSTEM_PROMPT,
        _build_prompt(resume_text, job_description, gap_summary, count),
    )

    payload = extract_json_object(result.content)
    deep_payload = payload.get("deep_analysis", {}) if isinstance(payload, dict) else {}
    projects_payload = payload.get("projects", []) if isinstance(payload, dict) else []
    summary_payload = payload.get("integration_summary", []) if isinstance(payload, dict) else []
    rewritten_resume = ""
    if isinstance(payload, dict):
        rewritten_resume = str(payload.get("rewritten_resume", "")).strip()

    deep_analysis = ResumeDeepAnalysis(
        candidate_positioning=str(deep_payload.get("candidate_positioning", "")).strip()
        or "Candidate shows relevant baseline experience and can strengthen role-specific depth via targeted project evidence.",
        top_gap_priorities=_to_list(deep_payload.get("top_gap_priorities"), max_items=6) or _to_list(gap_summary, max_items=4),
        experience_anchors=_to_list(deep_payload.get("experience_anchors"), max_items=8)
        or ["Resume baseline used as grounding evidence."],
        project_strategy=str(deep_payload.get("project_strategy", "")).strip()
        or "Build focused, implementation-heavy projects that directly map to target JD requirements.",
    )

    projects: list[GeneratedProjectPlan] = []
    if isinstance(projects_payload, list):
        for idx, item in enumerate(projects_payload[:count], start=1):
            if isinstance(item, dict):
                projects.append(_parse_project(item, idx, gap_summary))

    if not projects:
        projects = [_fallback_project(idx, gap_summary) for idx in range(1, count + 1)]

    integration_summary = _to_list(summary_payload, max_items=10)
    if not integration_summary:
        integration_summary = [
            "Added a targeted projects section aligned to high-priority JD gaps.",
            "Strengthened technical depth with architecture, implementation, and testing details.",
            "Kept wording grounded in existing experience scope to preserve credibility.",
        ]

    if not rewritten_resume:
        rewritten_resume = _fallback_rewritten_resume(resume_text, projects)

    return ResumeUpgradeResponse(
        deep_analysis=deep_analysis,
        projects=projects,
        integration_summary=integration_summary,
        rewritten_resume=rewritten_resume,
        provider=result.provider,
        model=result.model,
    )
