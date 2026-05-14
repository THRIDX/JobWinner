from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.models import (
    AnalyzeGapRequest,
    AnalyzeGapResponse,
    ExtractJdFromUrlRequest,
    ExtractJdFromUrlResponse,
    PdfTextResponse,
    ProviderCatalogItem,
    ProviderStatus,
    ProjectIdeasRequest,
    ProjectIdeasResponse,
    ResumeUpgradeRequest,
    ResumeUpgradeResponse,
    WorkflowRunRequest,
    WorkflowRunResponse,
)
from app.services.analysis_service import analyze_resume_gap
from app.services.jd_url_service import extract_jd_from_url
from app.services.llm_clients import LLMClientRegistry
from app.services.pdf_service import extract_text_from_pdf_bytes
from app.services.project_ideas_service import generate_project_ideas
from app.services.resume_upgrade_service import generate_resume_upgrade
from app.services.workflow_service import run_multi_agent_workflow
from app.workflows import full_workflow_spec

router = APIRouter(prefix="/api", tags=["jobwinner"])


@router.get("/providers", response_model=list[ProviderStatus])
def list_provider_status() -> list[ProviderStatus]:
    settings = get_settings()
    registry = LLMClientRegistry()
    configured = registry.configured_providers()
    return [
        ProviderStatus(provider="openai", configured="openai" in configured, model=settings.openai_model),
        ProviderStatus(provider="anthropic", configured="anthropic" in configured, model=settings.anthropic_model),
        ProviderStatus(provider="deepseek", configured="deepseek" in configured, model=settings.deepseek_model),
        ProviderStatus(provider="kimi", configured="kimi" in configured, model=settings.kimi_model),
        ProviderStatus(provider="gemini", configured="gemini" in configured, model=settings.gemini_model),
    ]


@router.get("/provider-catalog", response_model=list[ProviderCatalogItem])
def provider_catalog() -> list[ProviderCatalogItem]:
    registry = LLMClientRegistry()
    return registry.provider_catalog()


@router.get("/workflow-spec")
def workflow_spec() -> dict:
    return full_workflow_spec()


@router.post("/run-workflow", response_model=WorkflowRunResponse)
def run_workflow(payload: WorkflowRunRequest) -> WorkflowRunResponse:
    try:
        return run_multi_agent_workflow(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            html_template_resume=payload.html_template_resume,
            provider=payload.provider,
            providers=payload.providers,
            model_override=payload.model_override,
            output_language=payload.output_language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {exc}") from exc


@router.post("/analyze-gap", response_model=AnalyzeGapResponse)
def analyze_gap(payload: AnalyzeGapRequest) -> AnalyzeGapResponse:
    try:
        return analyze_resume_gap(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            providers=payload.providers,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Gap analysis failed: {exc}") from exc


@router.post("/project-ideas", response_model=ProjectIdeasResponse)
def project_ideas(payload: ProjectIdeasRequest) -> ProjectIdeasResponse:
    try:
        return generate_project_ideas(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            gap_summary=payload.gap_summary,
            providers=payload.providers,
            num_ideas=payload.num_ideas,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Project idea generation failed: {exc}") from exc


@router.post("/upgrade-resume", response_model=ResumeUpgradeResponse)
def upgrade_resume(payload: ResumeUpgradeRequest) -> ResumeUpgradeResponse:
    try:
        return generate_resume_upgrade(
            resume_text=payload.resume_text,
            job_description=payload.job_description,
            gap_summary=payload.gap_summary,
            providers=payload.providers,
            num_projects=payload.num_projects,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Resume upgrade failed: {exc}") from exc


@router.post("/extract-jd-from-url", response_model=ExtractJdFromUrlResponse)
def extract_jd(payload: ExtractJdFromUrlRequest) -> ExtractJdFromUrlResponse:
    try:
        return extract_jd_from_url(url=payload.url, providers=payload.providers)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"JD URL extraction failed: {exc}") from exc


@router.post("/extract-pdf-text", response_model=PdfTextResponse)
async def extract_pdf_text(file: UploadFile = File(...)) -> PdfTextResponse:
    filename = file.filename or "uploaded.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf file is supported.")

    file_bytes = await file.read()
    max_size_bytes = 15 * 1024 * 1024
    if len(file_bytes) > max_size_bytes:
        raise HTTPException(status_code=400, detail="PDF is too large. Limit is 15MB.")

    try:
        text, pages = extract_text_from_pdf_bytes(file_bytes)
        if len(text) < 20:
            raise ValueError("Extracted text is too short. Please upload a text-based PDF.")
        return PdfTextResponse(
            filename=filename,
            pages=pages,
            characters=len(text),
            text=text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"PDF extraction failed: {exc}") from exc
