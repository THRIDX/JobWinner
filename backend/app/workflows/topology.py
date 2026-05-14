from __future__ import annotations

from typing import Any, Dict

from app.workflows.prompts import (
    FINAL_WRITING_AGENT_SYSTEM_PROMPT,
    GAP_AGENT_SYSTEM_PROMPT,
    PRO_AGENT_SYSTEM_PROMPT,
    REPO_AGENT_SYSTEM_PROMPT,
)


WORKFLOW_TOPOLOGY: Dict[str, Any] = {
    "version": "jobwinner.multi_agent.v1",
    "entry_node": "gap_agent",
    "nodes": [
        {
            "node_id": "gap_agent",
            "agent_name": "Gap Analysis Agent",
            "status": "active",
            "inputs": ["raw_resume_text", "target_job_description"],
            "output": "GapReportText",
        },
        {
            "node_id": "pro_agent",
            "agent_name": "Project Planning Agent",
            "status": "active",
            "inputs": ["raw_resume_text", "GapReportText"],
            "output": "ProReportText",
        },
        {
            "node_id": "coding_agent",
            "agent_name": "Coding Agent",
            "status": "reserved_not_implemented",
            "inputs": ["ProReportText"],
            "output": "CodeArtifacts",
            "notes": "Branch A path is reserved in architecture only and intentionally not implemented at this stage.",
        },
        {
            "node_id": "repo_agent",
            "agent_name": "Writing Agent - Repo Phase",
            "status": "active",
            "inputs": ["ProReportText"],
            "output": "RepoReportText",
        },
        {
            "node_id": "final_writing_agent",
            "agent_name": "Writing Agent - Final Resume Phase",
            "status": "active",
            "inputs": ["raw_resume_text", "target_job_description", "RepoReportText", "html_template_resume"],
            "output": "FinalResumeTextAndHTML",
        },
    ],
    "edges": [
        {"from": "gap_agent", "to": "pro_agent"},
        {"from": "pro_agent", "to": "coding_agent", "branch": "A"},
        {"from": "pro_agent", "to": "repo_agent", "branch": "B"},
        {"from": "repo_agent", "to": "final_writing_agent", "branch": "B"},
    ],
}


def workflow_prompt_bundle() -> Dict[str, str]:
    return {
        "gap_agent": GAP_AGENT_SYSTEM_PROMPT,
        "pro_agent": PRO_AGENT_SYSTEM_PROMPT,
        "repo_agent": REPO_AGENT_SYSTEM_PROMPT,
        "final_writing_agent": FINAL_WRITING_AGENT_SYSTEM_PROMPT,
    }


def full_workflow_spec() -> Dict[str, Any]:
    return {
        "topology": WORKFLOW_TOPOLOGY,
        "artifact_format": {
            "type": "sectioned_plain_text",
            "description": "Agents return readable reports with clear markdown headings (## ...), not strict JSON.",
        },
        "prompts": workflow_prompt_bundle(),
    }
