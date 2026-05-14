from __future__ import annotations

from typing import List

from app.models import AnalyzeGapResponse, ProviderAnalysis, ProviderName
from app.services.llm_clients import LLMClientRegistry
from app.services.text_utils import split_bullets


GAP_SYSTEM_PROMPT = """You are a senior career coach and technical interviewer.
Analyze a candidate resume against a target job description.
Output concise, factual, and actionable content.
"""


def _build_gap_user_prompt(resume_text: str, job_description: str) -> str:
    return f"""
Please compare the resume with the target job.

Return sections in this exact markdown format:
## Strengths
- ...

## Gaps
- ...

## Actionable Suggestions
- ...

## Summary
...

Resume:
{resume_text}

Job Description:
{job_description}
""".strip()


def _extract_section(text: str, heading: str) -> str:
    marker = f"## {heading}"
    if marker not in text:
        return ""
    after = text.split(marker, 1)[1]
    stop_markers = ["## Strengths", "## Gaps", "## Actionable Suggestions", "## Summary"]
    for stop in stop_markers:
        if stop == marker:
            continue
        idx = after.find(stop)
        if idx != -1:
            after = after[:idx]
    return after.strip()


def _merge_unique(items: List[str], max_items: int = 8) -> List[str]:
    seen = set()
    merged: List[str] = []
    for item in items:
        normalized = item.lower().strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        merged.append(item.strip())
        if len(merged) >= max_items:
            break
    return merged


def analyze_resume_gap(
    resume_text: str,
    job_description: str,
    providers: List[ProviderName] | None = None,
) -> AnalyzeGapResponse:
    registry = LLMClientRegistry()
    active_providers = registry.resolve_provider_list(providers)
    if not active_providers:
        raise ValueError("No configured providers found. Please set API keys in .env.")

    prompt = _build_gap_user_prompt(resume_text, job_description)
    raw_results = registry.batch_generate(active_providers, GAP_SYSTEM_PROMPT, prompt)

    strengths_pool: List[str] = []
    gaps_pool: List[str] = []
    suggestions_pool: List[str] = []
    summaries: List[str] = []
    provider_outputs: List[ProviderAnalysis] = []

    for result in raw_results:
        strengths_pool.extend(split_bullets(_extract_section(result.content, "Strengths")))
        gaps_pool.extend(split_bullets(_extract_section(result.content, "Gaps")))
        suggestions_pool.extend(split_bullets(_extract_section(result.content, "Actionable Suggestions")))
        summary = _extract_section(result.content, "Summary")
        if summary:
            summaries.append(summary.strip())

        provider_outputs.append(
            ProviderAnalysis(
                provider=result.provider,
                model=result.model,
                raw_response=result.content,
            )
        )

    merged_strengths = _merge_unique(strengths_pool)
    merged_gaps = _merge_unique(gaps_pool)
    merged_suggestions = _merge_unique(suggestions_pool, max_items=12)
    merged_summary = "\n".join(_merge_unique(summaries, max_items=3)) or "No summary generated."

    return AnalyzeGapResponse(
        merged_summary=merged_summary,
        actionable_suggestions=merged_suggestions,
        strengths=merged_strengths,
        gaps=merged_gaps,
        provider_outputs=provider_outputs,
    )
