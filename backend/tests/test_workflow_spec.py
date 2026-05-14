from app.workflows import full_workflow_spec


def test_workflow_spec_contains_required_nodes() -> None:
    spec = full_workflow_spec()
    topology = spec["topology"]
    node_ids = [node["node_id"] for node in topology["nodes"]]

    assert "gap_agent" in node_ids
    assert "pro_agent" in node_ids
    assert "coding_agent" in node_ids
    assert "repo_agent" in node_ids
    assert "final_writing_agent" in node_ids


def test_branch_a_is_reserved() -> None:
    spec = full_workflow_spec()
    coding_node = next(node for node in spec["topology"]["nodes"] if node["node_id"] == "coding_agent")
    assert coding_node["status"] == "reserved_not_implemented"


def test_final_writing_prompt_enforces_isolation() -> None:
    prompt = full_workflow_spec()["prompts"]["final_writing_agent"]
    assert "You may read only these four inputs" in prompt
    assert "must never mention Vibe Coding" in prompt
    assert "no knowledge of any upstream agents" in prompt
