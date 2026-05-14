from app.services.text_utils import extract_json_object, split_bullets


def test_extract_json_object_from_code_block() -> None:
    text = """```json
{"project_name":"A","files":[{"path":"x.py","content":"print(1)"}]}
```"""
    payload = extract_json_object(text)
    assert payload["project_name"] == "A"
    assert isinstance(payload["files"], list)


def test_split_bullets() -> None:
    text = "- one\n2. two\n* three"
    assert split_bullets(text) == ["one", "two", "three"]
