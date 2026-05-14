from __future__ import annotations

from typing import Any, Dict


WORKFLOW_SPEC_VERSION = "jobwinner.multi_agent.v1"


def gap_file_schema() -> Dict[str, Any]:
    return {
        "type": "object",
        "required": [
            "meta",
            "capability_profile",
            "fit_assessment",
            "scoring",
            "skill_gaps",
            "improvement_plan",
            "executive_summary",
        ],
        "properties": {
            "meta": {
                "type": "object",
                "required": ["artifact_type", "version", "generated_at_utc", "language"],
                "properties": {
                    "artifact_type": {"const": "GapFile"},
                    "version": {"type": "string"},
                    "generated_at_utc": {"type": "string"},
                    "language": {"type": "string"},
                },
            },
            "capability_profile": {
                "type": "object",
                "required": ["core_skills", "tooling", "domain_knowledge", "experience_signals"],
                "properties": {
                    "core_skills": {"type": "array", "items": {"type": "string"}},
                    "tooling": {"type": "array", "items": {"type": "string"}},
                    "domain_knowledge": {"type": "array", "items": {"type": "string"}},
                    "experience_signals": {"type": "array", "items": {"type": "string"}},
                },
            },
            "fit_assessment": {
                "type": "object",
                "required": ["overall_fit", "fit_rationale", "role_suitability_flags"],
                "properties": {
                    "overall_fit": {"enum": ["Strong", "Moderate", "Stretch", "Low"]},
                    "fit_rationale": {"type": "array", "items": {"type": "string"}},
                    "role_suitability_flags": {"type": "array", "items": {"type": "string"}},
                },
            },
            "scoring": {
                "type": "object",
                "required": ["match_score", "dimension_scores"],
                "properties": {
                    "match_score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "dimension_scores": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["dimension", "weight", "score", "evidence"],
                            "properties": {
                                "dimension": {"type": "string"},
                                "weight": {"type": "integer", "minimum": 0, "maximum": 100},
                                "score": {"type": "integer", "minimum": 0, "maximum": 100},
                                "evidence": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                    },
                },
            },
            "skill_gaps": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "gap_id",
                        "gap_area",
                        "priority",
                        "severity",
                        "jd_expectation",
                        "current_signal",
                        "delta_statement",
                    ],
                    "properties": {
                        "gap_id": {"type": "string"},
                        "gap_area": {"type": "string"},
                        "priority": {"enum": ["P0", "P1", "P2"]},
                        "severity": {"enum": ["Critical", "High", "Medium", "Low"]},
                        "jd_expectation": {"type": "string"},
                        "current_signal": {"type": "string"},
                        "delta_statement": {"type": "string"},
                    },
                },
            },
            "improvement_plan": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["action_id", "target_gap_ids", "recommendation", "expected_evidence_gain"],
                    "properties": {
                        "action_id": {"type": "string"},
                        "target_gap_ids": {"type": "array", "items": {"type": "string"}},
                        "recommendation": {"type": "string"},
                        "expected_evidence_gain": {"type": "string"},
                    },
                },
            },
            "executive_summary": {"type": "string"},
        },
    }


def pro_file_schema() -> Dict[str, Any]:
    return {
        "type": "object",
        "required": ["meta", "planning_context", "portfolio_strategy", "project_specs"],
        "properties": {
            "meta": {
                "type": "object",
                "required": ["artifact_type", "version", "generated_at_utc", "language"],
                "properties": {
                    "artifact_type": {"const": "ProFile"},
                    "version": {"type": "string"},
                    "generated_at_utc": {"type": "string"},
                    "language": {"type": "string"},
                },
            },
            "planning_context": {
                "type": "object",
                "required": ["candidate_snapshot", "target_role", "assumptions"],
                "properties": {
                    "candidate_snapshot": {"type": "array", "items": {"type": "string"}},
                    "target_role": {"type": "string"},
                    "assumptions": {"type": "array", "items": {"type": "string"}},
                },
            },
            "portfolio_strategy": {
                "type": "object",
                "required": ["strategy_statement", "gap_coverage_map"],
                "properties": {
                    "strategy_statement": {"type": "string"},
                    "gap_coverage_map": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["gap_id", "covered_by_projects"],
                            "properties": {
                                "gap_id": {"type": "string"},
                                "covered_by_projects": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                    },
                },
            },
            "project_specs": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "project_id",
                        "title",
                        "positioning",
                        "business_problem",
                        "target_gap_ids",
                        "tech_framework",
                        "system_architecture",
                        "key_engineering_scope",
                        "delivery_plan",
                        "non_functional_requirements",
                        "validation_and_observability",
                        "quantitative_results",
                    ],
                    "properties": {
                        "project_id": {"type": "string"},
                        "title": {"type": "string"},
                        "positioning": {"type": "string"},
                        "business_problem": {"type": "string"},
                        "target_gap_ids": {"type": "array", "items": {"type": "string"}},
                        "tech_framework": {
                            "type": "object",
                            "required": ["languages", "runtime", "data", "infrastructure", "tooling"],
                            "properties": {
                                "languages": {"type": "array", "items": {"type": "string"}},
                                "runtime": {"type": "array", "items": {"type": "string"}},
                                "data": {"type": "array", "items": {"type": "string"}},
                                "infrastructure": {"type": "array", "items": {"type": "string"}},
                                "tooling": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                        "system_architecture": {
                            "type": "object",
                            "required": ["style", "components", "data_flow", "component_role_details"],
                            "properties": {
                                "style": {"type": "string"},
                                "components": {"type": "array", "items": {"type": "string"}},
                                "data_flow": {"type": "array", "items": {"type": "string"}},
                                "component_role_details": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                        "key_engineering_scope": {"type": "array", "items": {"type": "string"}},
                        "delivery_plan": {"type": "array", "items": {"type": "string"}},
                        "non_functional_requirements": {"type": "array", "items": {"type": "string"}},
                        "validation_and_observability": {"type": "array", "items": {"type": "string"}},
                        "quantitative_results": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["metric", "baseline", "target", "time_horizon", "business_impact"],
                                "properties": {
                                    "metric": {"type": "string"},
                                    "baseline": {"type": "string"},
                                    "target": {"type": "string"},
                                    "time_horizon": {"type": "string"},
                                    "business_impact": {"type": "string"},
                                },
                            },
                        },
                    },
                },
            },
        },
    }


def repo_file_schema() -> Dict[str, Any]:
    return {
        "type": "object",
        "required": ["meta", "program_overview", "project_reports", "cross_project_impact", "resume_ready_assets"],
        "properties": {
            "meta": {
                "type": "object",
                "required": ["artifact_type", "version", "generated_at_utc", "language"],
                "properties": {
                    "artifact_type": {"const": "RepoFile"},
                    "version": {"type": "string"},
                    "generated_at_utc": {"type": "string"},
                    "language": {"type": "string"},
                },
            },
            "program_overview": {"type": "array", "items": {"type": "string"}},
            "project_reports": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "project_id",
                        "title",
                        "execution_narrative",
                        "implemented_capabilities",
                        "architecture_realization",
                        "delivery_evidence",
                        "results_with_metrics",
                        "risk_and_tradeoff_notes",
                    ],
                    "properties": {
                        "project_id": {"type": "string"},
                        "title": {"type": "string"},
                        "execution_narrative": {"type": "array", "items": {"type": "string"}},
                        "implemented_capabilities": {"type": "array", "items": {"type": "string"}},
                        "architecture_realization": {"type": "array", "items": {"type": "string"}},
                        "delivery_evidence": {"type": "array", "items": {"type": "string"}},
                        "results_with_metrics": {"type": "array", "items": {"type": "string"}},
                        "risk_and_tradeoff_notes": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
            "cross_project_impact": {"type": "array", "items": {"type": "string"}},
            "resume_ready_assets": {
                "type": "object",
                "required": ["experience_bullets", "achievement_statements", "interview_briefs"],
                "properties": {
                    "experience_bullets": {"type": "array", "items": {"type": "string"}},
                    "achievement_statements": {"type": "array", "items": {"type": "string"}},
                    "interview_briefs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    }


def final_resume_output_schema() -> Dict[str, Any]:
    return {
        "type": "object",
        "required": ["meta", "tailoring_strategy", "updated_resume_text", "final_resume_html", "consistency_checks"],
        "properties": {
            "meta": {
                "type": "object",
                "required": ["artifact_type", "version", "generated_at_utc", "language"],
                "properties": {
                    "artifact_type": {"const": "FinalResumeFile"},
                    "version": {"type": "string"},
                    "generated_at_utc": {"type": "string"},
                    "language": {"type": "string"},
                },
            },
            "tailoring_strategy": {"type": "array", "items": {"type": "string"}},
            "updated_resume_text": {"type": "string"},
            "final_resume_html": {"type": "string"},
            "consistency_checks": {"type": "array", "items": {"type": "string"}},
        },
    }


def workflow_contract_bundle() -> Dict[str, Any]:
    return {
        "spec_version": WORKFLOW_SPEC_VERSION,
        "artifacts": {
            "GapFile": gap_file_schema(),
            "ProFile": pro_file_schema(),
            "RepoFile": repo_file_schema(),
            "FinalResumeFile": final_resume_output_schema(),
        },
    }
