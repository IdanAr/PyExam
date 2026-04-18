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
