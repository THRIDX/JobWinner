from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


ProviderName = Literal["openai", "anthropic", "deepseek", "kimi", "gemini"]
OutputLanguage = Literal["en", "zh"]


class AnalyzeGapRequest(BaseModel):
    resume_text: str = Field(..., min_length=20, description="Plain text resume content.")
    job_description: str = Field(..., min_length=20, description="Target role JD text.")
    providers: Optional[List[ProviderName]] = Field(
        default=None,
        description="Providers to use. If omitted, all configured providers are used.",
    )


class ExtractJdFromUrlRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=2048, description="Public HTTP(S) job posting URL.")
    providers: Optional[List[ProviderName]] = Field(
        default=None,
        description="Providers to use for JD extraction. First configured provider is used.",
    )


class ExtractJdFromUrlResponse(BaseModel):
    source_url: str
    page_title: str
    fetched_characters: int
    provider: ProviderName
    model: str
    text: str


class ProviderAnalysis(BaseModel):
    provider: ProviderName
    model: str
    raw_response: str


class AnalyzeGapResponse(BaseModel):
    merged_summary: str
    actionable_suggestions: List[str]
    strengths: List[str]
    gaps: List[str]
    provider_outputs: List[ProviderAnalysis]


class ProjectIdeasRequest(BaseModel):
    resume_text: str = Field(..., min_length=20)
    job_description: str = Field(..., min_length=20)
    gap_summary: str = Field(..., min_length=10)
    providers: Optional[List[ProviderName]] = Field(default=None)
    num_ideas: int = Field(default=3, ge=1, le=5)


class ProjectIdea(BaseModel):
    name: str
    why_it_matters: str
    skills_mapped: List[str]
    scope_weeks: str
    difficulty: str
    milestones: List[str]
    resume_bullets: List[str]
    gap_alignment: str


class ProjectIdeasResponse(BaseModel):
    ideas: List[ProjectIdea]
    provider: ProviderName
    model: str


class ResumeDeepAnalysis(BaseModel):
    candidate_positioning: str
    top_gap_priorities: List[str]
    experience_anchors: List[str]
    project_strategy: str


class GeneratedProjectPlan(BaseModel):
    name: str
    narrative: str
    target_gaps: List[str]
    goal: str
    expected_effect: str
    technical_stack: List[str]
    architecture: str
    implementation_details: List[str]
    delivery_plan: List[str]
    testing_and_observability: List[str]
    outcome_metrics: List[str]
    authenticity_guards: List[str]
    resume_bullets: List[str]
    interview_talking_points: List[str]


class ResumeUpgradeRequest(BaseModel):
    resume_text: str = Field(..., min_length=20)
    job_description: str = Field(..., min_length=20)
    gap_summary: str = Field(..., min_length=10)
    providers: Optional[List[ProviderName]] = Field(default=None)
    num_projects: int = Field(default=3, ge=1, le=5)


class ResumeUpgradeResponse(BaseModel):
    deep_analysis: ResumeDeepAnalysis
    projects: List[GeneratedProjectPlan]
    integration_summary: List[str]
    rewritten_resume: str
    provider: ProviderName
    model: str


class PdfTextResponse(BaseModel):
    filename: str
    pages: int
    characters: int
    text: str


class ProviderStatus(BaseModel):
    provider: ProviderName
    configured: bool
    model: str


class WorkflowRunRequest(BaseModel):
    resume_text: str = Field(..., min_length=20, description="Plain text resume content.")
    job_description: str = Field(..., min_length=20, description="Target role JD text.")
    html_template_resume: Optional[str] = Field(
        default=None,
        description="Optional HTML template text used by the final writing agent.",
    )
    provider: Optional[ProviderName] = Field(
        default=None,
        description="Single provider to use for this run. Recommended for stability.",
    )
    providers: Optional[List[ProviderName]] = Field(
        default=None,
        description="Providers to use. If omitted, first configured provider is used.",
    )
    model_override: Optional[str] = Field(
        default=None,
        description="Optional model name override for the selected provider.",
    )
    output_language: OutputLanguage = Field(
        default="en",
        description="Final resume output language: 'en' or 'zh'.",
    )


class WorkflowMatchScore(BaseModel):
    metric: str
    score: int = Field(..., ge=0, le=100)
    insight: str = ""


class WorkflowProjectCard(BaseModel):
    title: str
    tech_stack: List[str] = Field(default_factory=list)
    technical_details: List[str] = Field(default_factory=list)
    tooling_notes: str = ""
    expected_outcome: str = ""
    summary: str = ""


class WorkflowRunResponse(BaseModel):
    workflow_version: str
    provider: ProviderName
    model: str
    gap_report: str
    gap_summary: str = ""
    suggested_roles: List[str] = Field(default_factory=list)
    job_keywords: List[str] = Field(default_factory=list)
    match_scores: List[WorkflowMatchScore] = Field(default_factory=list)
    pro_report: str
    featured_projects: List[WorkflowProjectCard] = Field(default_factory=list)
    repo_report: str
    final_report: str
    final_resume_text: str
    final_resume_html: str
    raw_agent_outputs: Dict[str, str]


class ProviderCatalogItem(BaseModel):
    provider: ProviderName
    configured: bool
    current_model: str
    recommended_models: List[str]
    env_api_key: str
    env_model: str
    env_base_url: Optional[str] = None
