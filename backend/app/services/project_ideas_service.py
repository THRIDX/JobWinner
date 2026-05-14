from __future__ import annotations

from typing import List

from app.models import ProjectIdea, ProjectIdeasResponse, ProviderName
from app.services.llm_clients import LLMClientRegistry
from app.services.text_utils import extract_json_object


PROJECT_IDEAS_SYSTEM_PROMPT = """You are a senior tech lead and career coach.
Design portfolio project ideas that directly close candidate resume gaps for a target role.
Return valid JSON only.
"""


def _fallback_idea(gap_summary: str) -> ProjectIdea:
    return ProjectIdea(
        name="Targeted Gap-Closing Project",
        why_it_matters="This project directly demonstrates ability in missing skills from the gap summary.",
        skills_mapped=["System design", "Implementation", "Testing", "Communication"],
        scope_weeks="2-3 weeks part-time",
        difficulty="Intermediate",
        milestones=[
            "Week 1: Define scope and build MVP",
            "Week 2: Add measurable outcomes and polish",
            "Week 3: Prepare README and interview narrative",
        ],
        resume_bullets=[
            "Built an end-to-end project to address identified role gaps.",
            "Delivered measurable improvements and documented architecture decisions.",
        ],
        gap_alignment=gap_summary[:300],
    )


def generate_project_ideas(
    resume_text: str,
    job_description: str,
    gap_summary: str,
    providers: List[ProviderName] | None = None,
    num_ideas: int = 3,
) -> ProjectIdeasResponse:
    registry = LLMClientRegistry()
    active_providers = registry.resolve_provider_list(providers)
    if not active_providers:
        raise ValueError("No configured providers found. Please set API keys in .env.")

    provider = active_providers[0]
    count = min(max(num_ideas, 1), 5)
    user_prompt = f"""
Generate {count} practical portfolio project ideas.
Return JSON only with schema:
{{
  "ideas": [
    {{
      "name": "string",
      "why_it_matters": "string",
      "skills_mapped": ["skill1", "skill2"],
      "scope_weeks": "string",
      "difficulty": "Beginner|Intermediate|Advanced",
      "milestones": ["m1", "m2", "m3"],
      "resume_bullets": ["bullet1", "bullet2"],
      "gap_alignment": "how this idea maps to identified gap"
    }}
  ]
}}

Constraints:
- no code generation
- focus on project direction and plan only
- each idea must be distinct
- keep each field concise and actionable

Resume:
{resume_text}

Job Description:
{job_description}

Gap Summary:
{gap_summary}
""".strip()

    result = registry.generate(provider, PROJECT_IDEAS_SYSTEM_PROMPT, user_prompt)
    payload = extract_json_object(result.content)
    ideas_payload = payload.get("ideas", []) if isinstance(payload, dict) else []

    ideas: list[ProjectIdea] = []
    if isinstance(ideas_payload, list):
        for item in ideas_payload[:count]:
            if not isinstance(item, dict):
                continue
            try:
                ideas.append(
                    ProjectIdea(
                        name=str(item.get("name", "")).strip() or "Untitled Project",
                        why_it_matters=str(item.get("why_it_matters", "")).strip() or "No reason provided.",
                        skills_mapped=[str(x) for x in (item.get("skills_mapped") or [])][:8],
                        scope_weeks=str(item.get("scope_weeks", "2-3 weeks")),
                        difficulty=str(item.get("difficulty", "Intermediate")),
                        milestones=[str(x) for x in (item.get("milestones") or [])][:6],
                        resume_bullets=[str(x) for x in (item.get("resume_bullets") or [])][:4],
                        gap_alignment=str(item.get("gap_alignment", "")).strip(),
                    )
                )
            except Exception:  # noqa: BLE001
                continue

    if not ideas:
        ideas = [_fallback_idea(gap_summary)]

    return ProjectIdeasResponse(
        ideas=ideas,
        provider=result.provider,
        model=result.model,
    )
