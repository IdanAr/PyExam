from pathlib import Path
from generator import load_notebooks

SUBJECTS = Path(__file__).parent.parent / "Subjects"


def test_load_notebooks_returns_non_empty_string():
    text = load_notebooks(SUBJECTS)
    assert isinstance(text, str)
    assert len(text) > 500


def test_load_notebooks_includes_key_subjects():
    text = load_notebooks(SUBJECTS)
    assert "Pandas" in text
    assert "Variables" in text


def test_load_notebooks_handles_missing_dir():
    text = load_notebooks(Path("/nonexistent/path"))
    assert text == ""


def test_load_notebooks_skips_unreadable_files(tmp_path):
    bad = tmp_path / "bad.ipynb"
    bad.write_bytes(b"\x90\x91\x92")  # invalid JSON bytes
    text = load_notebooks(tmp_path)
    assert text == ""


import json
from unittest.mock import MagicMock
from generator import generate_exam


def _make_mock_exam():
    mcq = [
        {
            "subject": "Test", "question": f"Q{i}?",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "correct": "A",
        }
        for i in range(20)
    ]
    code = [
        {
            "subject": "Test", "prompt": "Write code:",
            "expected_output": "5", "solution_code": "print(5)",
        }
        for _ in range(6)
    ]
    return {"mcq": mcq, "code": code}


def _make_client(response_text):
    client = MagicMock()
    response = MagicMock()
    response.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = response
    return client


def test_generate_exam_returns_correct_counts():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    assert len(result["mcq"]) == 20
    assert len(result["code"]) == 6


def test_generate_exam_mcq_structure():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    for q in result["mcq"]:
        assert q["correct"] in ("A", "B", "C", "D")
        assert set(q["options"].keys()) == {"A", "B", "C", "D"}
        assert "question" in q and "subject" in q


def test_generate_exam_code_structure():
    client = _make_client(json.dumps(_make_mock_exam()))
    result = generate_exam("notebook text", client)
    for q in result["code"]:
        assert "expected_output" in q
        assert "solution_code" in q
        assert "prompt" in q
        assert "subject" in q


def test_generate_exam_retries_on_bad_json():
    client = MagicMock()
    bad = MagicMock()
    bad.content = [MagicMock(text="not json at all")]
    good = MagicMock()
    good.content = [MagicMock(text=json.dumps(_make_mock_exam()))]
    client.messages.create.side_effect = [bad, good]

    result = generate_exam("text", client)
    assert len(result["mcq"]) == 20
    assert client.messages.create.call_count == 2


def test_generate_exam_raises_after_two_failures():
    import pytest
    client = _make_client("bad json")
    with pytest.raises(ValueError):
        generate_exam("text", client)


def test_generate_exam_handles_markdown_wrapped_json():
    wrapped = "```json\n" + json.dumps(_make_mock_exam()) + "\n```"
    client = _make_client(wrapped)
    result = generate_exam("text", client)
    assert len(result["mcq"]) == 20
