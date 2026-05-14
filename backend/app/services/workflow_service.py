from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, List

from app.config import PROJECT_ROOT
from app.models import (
    OutputLanguage,
    ProviderName,
    WorkflowMatchScore,
    WorkflowProjectCard,
    WorkflowRunResponse,
)
from app.services.llm_clients import LLMClientRegistry
from app.workflows import (
    FINAL_WRITING_AGENT_SYSTEM_PROMPT,
    GAP_AGENT_SYSTEM_PROMPT,
    PRO_AGENT_SYSTEM_PROMPT,
    REPO_AGENT_SYSTEM_PROMPT,
    WORKFLOW_SPEC_VERSION,
)

MAX_PROMPT_CHARS = 22000
DEFAULT_TEMPLATE_FILE = "cv_cn.html"
MAX_ERROR_PREVIEW_CHARS = 260
MAX_FRONTEND_SUMMARY_CHARS = 1000


def _clip(text: str, limit: int = MAX_PROMPT_CHARS) -> str:
    return text[:limit]


def _preview(text: str, limit: int = MAX_ERROR_PREVIEW_CHARS) -> str:
    compact = " ".join((text or "").split())
    if len(compact) <= limit:
        return compact
    return compact[:limit] + "..."


def _load_default_template() -> str:
    template_path = Path(PROJECT_ROOT) / DEFAULT_TEMPLATE_FILE
    if template_path.exists():
        return template_path.read_text(encoding="utf-8")
    return """<!doctype html>
<html lang="en">
<head><meta charset="UTF-8"><title>Resume</title></head>
<body><main>{{RESUME_CONTENT}}</main></body>
</html>"""


def _ensure_non_empty(stage_name: str, text: str) -> str:
    if not text or len(text.strip()) < 30:
        raise ValueError(f"{stage_name} returned empty or too short content.")
    return text.strip()


def _extract_section(text: str, heading: str) -> str:
    pattern = re.compile(
        rf"(?is)^##\s*{re.escape(heading)}\s*$\n?(.*?)(?=^\s*##\s+|\Z)",
        re.MULTILINE,
    )
    match = pattern.search(text or "")
    if not match:
        return ""
    return match.group(1).strip()


def _extract_first_html_document(text: str) -> str:
    match = re.search(r"(?is)<!doctype html.*?</html>|<html.*?</html>", text or "")
    if match:
        return match.group(0).strip()
    return ""


def _extract_json_object(text: str) -> dict[str, Any]:
    if not text:
        return {}

    fenced = re.search(r"```json\s*(\{.*?\})\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        candidate = fenced.group(1).strip()
    else:
        inline = re.search(r"(\{[\s\S]*\})", text)
        if not inline:
            return {}
        candidate = inline.group(1).strip()

    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        parsed = int(float(value))
    except (TypeError, ValueError):
        return default
    return max(0, min(100, parsed))


def _clip_frontend_summary(text: str, limit: int = MAX_FRONTEND_SUMMARY_CHARS) -> str:
    compact = (text or "").strip()
    if len(compact) <= limit:
        return compact
    return compact[:limit].rstrip() + "..."


def _normalize_tag_list(raw_values: Any, limit: int = 8) -> list[str]:
    if not isinstance(raw_values, list):
        return []
    seen: set[str] = set()
    tags: list[str] = []
    for value in raw_values:
        tag = str(value).strip()
        if not tag:
            continue
        if len(tag) > 36:
            tag = tag[:36].rstrip()
        key = tag.casefold()
        if key in seen:
            continue
        seen.add(key)
        tags.append(tag)
        if len(tags) >= limit:
            break
    return tags


def _normalize_detail_list(raw_values: Any, limit: int = 5) -> list[str]:
    if not isinstance(raw_values, list):
        return []
    details: list[str] = []
    seen: set[str] = set()
    for value in raw_values:
        text = " ".join(str(value).strip().split())
        if not text:
            continue
        if len(text) > 180:
            text = text[:180].rstrip() + "..."
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        details.append(text)
        if len(details) >= limit:
            break
    return details


def _parse_gap_frontend_payload(
    gap_report: str,
) -> tuple[str, list[WorkflowMatchScore], list[str], list[str]]:
    payload_section = _extract_section(gap_report, "Frontend Summary Payload")
    payload = _extract_json_object(payload_section)

    summary = str(payload.get("summary", "")).strip()
    if not summary:
        summary = _extract_section(gap_report, "Executive Summary")
    if not summary:
        summary = _preview(gap_report, limit=MAX_FRONTEND_SUMMARY_CHARS)
    summary = _clip_frontend_summary(summary)

    raw_scores = payload.get("match_scores", [])
    parsed_scores: list[WorkflowMatchScore] = []
    if isinstance(raw_scores, list):
        for item in raw_scores:
            if not isinstance(item, dict):
                continue
            metric = str(item.get("metric", "")).strip()
            if not metric:
                continue
            parsed_scores.append(
                WorkflowMatchScore(
                    metric=metric,
                    score=_safe_int(item.get("score"), 0),
                    insight=str(item.get("insight", "")).strip(),
                ),
            )

    if not parsed_scores:
        line_matches = re.findall(
            r"(?im)^\s*(?:-|\*|\d+\.)\s*([^:\n]{3,50})[:：]\s*(\d{1,3})(?:/100)?\s*(.*)$",
            gap_report,
        )
        for metric, score, insight in line_matches[:3]:
            parsed_scores.append(
                WorkflowMatchScore(
                    metric=metric.strip(),
                    score=_safe_int(score, 0),
                    insight=insight.strip(),
                ),
            )

    if len(parsed_scores) > 3:
        parsed_scores = parsed_scores[:3]

    suggested_roles = _normalize_tag_list(payload.get("suggested_roles"), limit=4)
    job_keywords = _normalize_tag_list(payload.get("job_keywords"), limit=8)

    return summary, parsed_scores, suggested_roles, job_keywords


def _parse_projects_frontend_payload(pro_report: str) -> list[WorkflowProjectCard]:
    payload_section = _extract_section(pro_report, "Frontend Projects Payload")
    payload = _extract_json_object(payload_section)
    raw_projects = payload.get("projects", [])

    cards: list[WorkflowProjectCard] = []
    if isinstance(raw_projects, list):
        for item in raw_projects:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()
            if not title:
                continue
            tech_stack_raw = item.get("tech_stack", [])
            if isinstance(tech_stack_raw, list):
                tech_stack = [str(v).strip() for v in tech_stack_raw if str(v).strip()]
            else:
                tech_stack = []
            technical_details = _normalize_detail_list(item.get("technical_details"), limit=5)
            cards.append(
                WorkflowProjectCard(
                    title=title,
                    tech_stack=tech_stack[:8],
                    technical_details=technical_details,
                    tooling_notes=str(item.get("tooling_notes", "")).strip(),
                    expected_outcome=str(item.get("expected_outcome", "")).strip(),
                    summary=str(item.get("summary", "")).strip(),
                ),
            )

    if cards:
        return cards[:3]

    for idx in (1, 2, 3):
        section = _extract_section(pro_report, f"Project {idx} Specification")
        if not section:
            continue
        lines = [line.strip() for line in section.splitlines() if line.strip()]
        title = lines[0][:90] if lines else f"Project {idx}"
        stack_line = next((ln for ln in lines if "stack" in ln.lower() or "tech" in ln.lower()), "")
        tool_line = next((ln for ln in lines if "tool" in ln.lower() or "observability" in ln.lower()), "")
        outcome_line = next((ln for ln in lines if "impact" in ln.lower() or "outcome" in ln.lower()), "")
        summary = " ".join(lines[:4])[:220]
        tech_items = re.split(r"[,/|]", stack_line.split(":", maxsplit=1)[-1]) if stack_line else []
        tech_stack = [item.strip() for item in tech_items if item.strip()][:8]
        detail_candidates = [
            ln for ln in lines
            if any(
                key in ln.lower()
                for key in ("architecture", "component", "implementation", "pipeline", "data flow", "service")
            )
        ]
        cards.append(
            WorkflowProjectCard(
                title=title,
                tech_stack=tech_stack,
                technical_details=_normalize_detail_list(detail_candidates, limit=5),
                tooling_notes=tool_line,
                expected_outcome=outcome_line,
                summary=summary,
            ),
        )
    return cards[:3]


def _parse_final_outputs(final_report: str, template_text: str) -> tuple[str, str]:
    final_text = _extract_section(final_report, "Final Resume Text")
    final_html = _extract_section(final_report, "Final Resume HTML")

    if not final_text:
        final_text = final_report.strip()
    if not final_html:
        final_html = _extract_first_html_document(final_report)
    if not final_html:
        safe_text = final_text.replace("<", "&lt;").replace(">", "&gt;")
        final_html = template_text.replace("{{RESUME_CONTENT}}", safe_text)
    return final_text, final_html


def _generate_stage_text(
    registry: LLMClientRegistry,
    provider: ProviderName,
    stage_name: str,
    system_prompt: str,
    user_prompt: str,
    model_override: str | None = None,
) -> str:
    first = registry.generate(provider, system_prompt, user_prompt, model_override=model_override)
    content = (first.content or "").strip()
    if len(content) >= 30:
        return content

    retry_prompt = (
        user_prompt
        + "\n\nFORMAT REMINDER: Return plain text with clear '## Heading' sections as requested."
    )
    second = registry.generate(provider, system_prompt, retry_prompt, model_override=model_override)
    retry_content = (second.content or "").strip()
    if len(retry_content) >= 30:
        return retry_content

    raise ValueError(f"{stage_name} failed to produce usable content. Preview: {_preview(retry_content or content)}")


def _build_gap_user_prompt(
    resume_text: str,
    job_description: str,
    output_language: OutputLanguage,
) -> str:
    language_name = "Chinese" if output_language == "zh" else "English"
    return f"""
Input A: User raw resume text
{_clip(resume_text)}

Input B: Target job description
{_clip(job_description)}

Please provide a complete Gap analysis report with the required headings.
IMPORTANT:
- In "## Executive Summary", write 1-2 concise paragraphs only.
- LANGUAGE REQUIREMENT: write all sections in {language_name}.
- In "## Frontend Summary Payload", provide strict JSON with:
  {{
    "summary": "...",
    "suggested_roles": ["...", "..."],
    "job_keywords": ["...", "..."],
    "match_scores": [
      {{"metric": "Keyword Alignment", "score": 0-100, "insight": "..."}},
      {{"metric": "Project Relevance", "score": 0-100, "insight": "..."}},
      {{"metric": "Business Impact Expression", "score": 0-100, "insight": "..."}}
    ]
  }}
""".strip()


def _build_pro_user_prompt(
    resume_text: str,
    gap_report: str,
    output_language: OutputLanguage,
) -> str:
    language_name = "Chinese" if output_language == "zh" else "English"
    return f"""
Input A: User raw resume text
{_clip(resume_text)}

Input B: Gap analysis report
{_clip(gap_report)}

Please provide a complete project planning report with the required headings.
IMPORTANT:
- LANGUAGE REQUIREMENT: write all non-JSON sections in {language_name}.
- In "## Frontend Projects Payload", provide strict JSON with exactly 3 projects:
  {{
    "projects": [
      {{
        "title": "...",
        "tech_stack": ["...", "..."],
        "technical_details": ["...", "..."],
        "tooling_notes": "...",
        "expected_outcome": "...",
        "summary": "..."
      }}
    ]
  }}
""".strip()


def _build_repo_user_prompt(pro_report: str) -> str:
    return f"""
Input: Project planning report
{_clip(pro_report)}

Please provide a complete project completion report with the required headings.
""".strip()


def _build_final_user_prompt(
    resume_text: str,
    job_description: str,
    repo_report: str,
    html_template_resume: str,
    output_language: OutputLanguage,
) -> str:
    language_name = "Chinese" if output_language == "zh" else "English"
    return f"""
Input A: User raw resume text
{_clip(resume_text)}

Input B: Target job description
{_clip(job_description)}

Input C: Repo report text
{_clip(repo_report)}

Input D: HTML template resume
{_clip(html_template_resume)}

Please provide final resume outputs with the required headings.
LANGUAGE REQUIREMENT:
- Write all content under "## Final Resume Text" in {language_name}.
- The visible text in "## Final Resume HTML" must also be {language_name}.
TIME CONTEXT (MANDATORY):
- Current time is March 2026.
- You may assign realistic project dates and durations relative to March 2026.
CONTENT SAFETY + CREDIBILITY:
- Keep project statements realistic for personal portfolio work.
- Avoid exaggerated claims like huge user scale, dramatic cost reductions, or enterprise-wide ownership unless explicitly supported.
- Keep Personal Information and Education before experience sections in both text and HTML outputs.
- Preserve original user experiences whenever possible; only remove entries that are redundant/conflicting/clearly low-value.
- Preserve the user's original major resume framework and existing project boundaries by default.
- Do not merge distinct existing projects unless they are clearly duplicate/conflicting.
- Insert new generated projects as additional entries under relevant sections, rather than replacing existing projects.
""".strip()


def run_multi_agent_workflow(
    resume_text: str,
    job_description: str,
    html_template_resume: str | None,
    provider: ProviderName | None = None,
    providers: List[ProviderName] | None = None,
    model_override: str | None = None,
    output_language: OutputLanguage = "en",
) -> WorkflowRunResponse:
    registry = LLMClientRegistry()
    configured = registry.configured_providers()
    if provider:
        if provider not in configured:
            raise ValueError(f"Provider '{provider}' is not configured. Please set its API key in .env.")
        active_provider = provider
    else:
        active_provider = None

    if not active_provider:
        active_providers = registry.resolve_provider_list(providers)
        active_provider = active_providers[0] if active_providers else None

    if not active_provider:
        raise ValueError("No configured providers found. Please set API keys in .env.")

    template_text = (html_template_resume or "").strip() or _load_default_template()
    selected_provider = active_provider

    gap_report = _ensure_non_empty(
        "Gap Agent",
        _generate_stage_text(
            registry,
            selected_provider,
            "Gap Agent",
            GAP_AGENT_SYSTEM_PROMPT,
            _build_gap_user_prompt(resume_text, job_description, output_language),
            model_override=model_override,
        ),
    )

    pro_report = _ensure_non_empty(
        "Pro Agent",
        _generate_stage_text(
            registry,
            selected_provider,
            "Pro Agent",
            PRO_AGENT_SYSTEM_PROMPT,
            _build_pro_user_prompt(resume_text, gap_report, output_language),
            model_override=model_override,
        ),
    )

    repo_report = _ensure_non_empty(
        "Repo Agent",
        _generate_stage_text(
            registry,
            selected_provider,
            "Repo Agent",
            REPO_AGENT_SYSTEM_PROMPT,
            _build_repo_user_prompt(pro_report),
            model_override=model_override,
        ),
    )

    final_report = _ensure_non_empty(
        "Final Writing Agent",
        _generate_stage_text(
            registry,
            selected_provider,
            "Final Writing Agent",
            FINAL_WRITING_AGENT_SYSTEM_PROMPT,
            _build_final_user_prompt(resume_text, job_description, repo_report, template_text, output_language),
            model_override=model_override,
        ),
    )

    final_resume_text, final_resume_html = _parse_final_outputs(final_report, template_text)
    gap_summary, match_scores, suggested_roles, job_keywords = _parse_gap_frontend_payload(gap_report)
    featured_projects = _parse_projects_frontend_payload(pro_report)
    model_name = model_override or registry._model_for(selected_provider)  # noqa: SLF001

    return WorkflowRunResponse(
        workflow_version=WORKFLOW_SPEC_VERSION,
        provider=selected_provider,
        model=model_name,
        gap_report=gap_report,
        gap_summary=gap_summary,
        suggested_roles=suggested_roles,
        job_keywords=job_keywords,
        match_scores=match_scores,
        pro_report=pro_report,
        featured_projects=featured_projects,
        repo_report=repo_report,
        final_report=final_report,
        final_resume_text=final_resume_text,
        final_resume_html=final_resume_html,
        raw_agent_outputs={
            "gap_agent": gap_report,
            "pro_agent": pro_report,
            "repo_agent": repo_report,
            "final_writing_agent": final_report,
        },
    )
