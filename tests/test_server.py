"""Tests for the Pyxam FastAPI server endpoints."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from server import app

client = TestClient(app)

# ── Fixtures ──────────────────────────────────────────────────────────────────

MINIMAL_EXAM = {
    "mcq": [
        {
            "subject": "Control Flow",
            "question": "What does range(3) produce?",
            "code_snippet": "",
            "options": {"A": "0,1,2", "B": "1,2,3", "C": "0,1,2,3", "D": "Error"},
            "correct": "A",
        }
    ] * 20,
    "code": [
        {
            "subject": "Control Flow",
            "prompt": "Write code that produces the following output:",
            "expected_output": "hello",
            "solution_code": 'print("hello")',
        }
    ] * 6,
}

MINIMAL_RESULTS = {
    "mcq_results": [{"correct": True, "correct_answer": "A", "explanation": ""}] * 20,
    "code_results": [
        {"score": 10, "actual_output": "hello", "explanation": "Perfect."}
    ] * 6,
    "score": 100,
}


# ── /api/history ──────────────────────────────────────────────────────────────

class TestGetHistory:
    def test_returns_200_with_correct_shape(self, tmp_path):
        history = [
            {
                "generated_at": "2026-04-18T22:49:45",
                "questions": ["q1", "q2"],
                "mastered": ["q1"],
                "score": 80,
            }
        ]
        hist_file = tmp_path / "question_history.json"
        hist_file.write_text(json.dumps(history))

        with patch("server.load_history", return_value=history):
            resp = client.get("/api/history")

        assert resp.status_code == 200
        data = resp.json()
        assert "sessions" in data
        assert "stats" in data
        assert isinstance(data["sessions"], list)

    def test_empty_history(self):
        with patch("server.load_history", return_value=[]):
            resp = client.get("/api/history")

        assert resp.status_code == 200
        data = resp.json()
        assert data["sessions"] == []
        assert data["stats"]["sessions_count"] == 0
        assert data["stats"]["avg_score"] is None
        assert data["stats"]["mastery_rate"] == 0

    def test_stats_computed_correctly(self):
        history = [
            {"generated_at": "2026-01-01T00:00:00", "questions": ["a","b"], "mastered": ["a"], "score": 60},
            {"generated_at": "2026-01-02T00:00:00", "questions": ["c","d"], "mastered": ["c","d"], "score": 80},
        ]
        with patch("server.load_history", return_value=history):
            resp = client.get("/api/history")

        data = resp.json()
        assert data["stats"]["sessions_count"] == 2
        assert data["stats"]["total_questions_seen"] == 4
        assert data["stats"]["avg_score"] == 70
        assert data["stats"]["mastery_rate"] == 75  # 3/4

    def test_sessions_expose_score_field(self):
        history = [
            {"generated_at": "2026-01-01T00:00:00", "questions": ["q"], "mastered": [], "score": 42},
        ]
        with patch("server.load_history", return_value=history):
            resp = client.get("/api/history")

        assert resp.json()["sessions"][0]["score"] == 42

    def test_sessions_without_score_return_none(self):
        history = [
            {"generated_at": "2026-01-01T00:00:00", "questions": ["q"], "mastered": []},
        ]
        with patch("server.load_history", return_value=history):
            resp = client.get("/api/history")

        assert resp.json()["sessions"][0]["score"] is None


# ── /api/generate ─────────────────────────────────────────────────────────────

class TestGenerate:
    def test_returns_exam_with_correct_structure(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="some content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", return_value=MINIMAL_EXAM),
            patch("server.save_exam_to_history"),
        ):
            resp = client.post("/api/generate")

        assert resp.status_code == 200
        data = resp.json()
        assert "mcq" in data and "code" in data
        assert len(data["mcq"]) == 20
        assert len(data["code"]) == 6

    def test_mcq_question_has_required_fields(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", return_value=MINIMAL_EXAM),
            patch("server.save_exam_to_history"),
        ):
            resp = client.post("/api/generate")

        q = resp.json()["mcq"][0]
        for field in ("subject", "question", "options", "correct"):
            assert field in q

    def test_code_question_has_required_fields(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", return_value=MINIMAL_EXAM),
            patch("server.save_exam_to_history"),
        ):
            resp = client.post("/api/generate")

        q = resp.json()["code"][0]
        for field in ("subject", "prompt", "expected_output"):
            assert field in q

    def test_returns_422_when_no_notebooks(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value=""),
        ):
            resp = client.post("/api/generate")

        assert resp.status_code == 422

    def test_returns_502_on_claude_failure(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", side_effect=ValueError("bad JSON")),
        ):
            resp = client.post("/api/generate")

        assert resp.status_code == 502

    def test_history_is_saved_after_generate(self):
        save_mock = MagicMock()
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", return_value=MINIMAL_EXAM),
            patch("server.save_exam_to_history", save_mock),
        ):
            client.post("/api/generate")

        save_mock.assert_called_once_with(MINIMAL_EXAM)

    def test_returns_500_without_api_key(self):
        with patch("server.os.environ.get", return_value=None):
            resp = client.post("/api/generate")
        assert resp.status_code == 500


# ── /api/evaluate ─────────────────────────────────────────────────────────────

class TestEvaluate:
    def _payload(self, mcq_answers=None, code_answers=None):
        return {
            "exam": MINIMAL_EXAM,
            "mcq_answers": mcq_answers or {"0": "A"},
            "code_answers": code_answers or {"0": 'print("hello")'},
        }

    def test_returns_results_with_correct_structure(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload())

        assert resp.status_code == 200
        data = resp.json()
        assert "score" in data
        assert "mcq_results" in data
        assert "code_results" in data

    def test_score_is_integer_in_range(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload())

        score = resp.json()["score"]
        assert isinstance(score, int)
        assert 0 <= score <= 100

    def test_mcq_results_count_matches_exam(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload())

        assert len(resp.json()["mcq_results"]) == 20

    def test_code_results_count_matches_exam(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload())

        assert len(resp.json()["code_results"]) == 6

    def test_string_keys_converted_to_int_for_evaluator(self):
        captured = {}

        def capture_evaluate(exam, mcq, code, client):
            captured["mcq"] = mcq
            captured["code"] = code
            return MINIMAL_RESULTS

        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", side_effect=capture_evaluate),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            client.post("/api/evaluate", json=self._payload(
                mcq_answers={"0": "A", "5": "B"},
                code_answers={"2": "print(1)"},
            ))

        assert all(isinstance(k, int) for k in captured["mcq"])
        assert all(isinstance(k, int) for k in captured["code"])

    def test_returns_502_on_claude_failure(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", side_effect=ValueError("bad JSON")),
        ):
            resp = client.post("/api/evaluate", json=self._payload())

        assert resp.status_code == 502

    def test_save_correct_answers_called(self):
        save_mock = MagicMock()
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers", save_mock),
            patch("server._save_score"),
        ):
            client.post("/api/evaluate", json=self._payload())

        save_mock.assert_called_once()

    def test_save_score_called_with_correct_value(self):
        score_mock = MagicMock()
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score", score_mock),
        ):
            client.post("/api/evaluate", json=self._payload())

        score_mock.assert_called_once_with(100)

    def test_empty_answers_still_accepted(self):
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload(
                mcq_answers={}, code_answers={}
            ))

        assert resp.status_code == 200

    def test_missing_exam_field_returns_422(self):
        resp = client.post("/api/evaluate", json={"mcq_answers": {}, "code_answers": {}})
        assert resp.status_code == 422

    def test_non_numeric_answer_key_returns_422(self):
        """Non-integer keys in mcq_answers or code_answers must return 422, not 500."""
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers"),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload(mcq_answers={"abc": "A"}))
        assert resp.status_code == 422

    def test_save_correct_answers_failure_still_returns_results(self):
        """A disk error in save_correct_answers must not hide the evaluation results."""
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.evaluate_exam", return_value=MINIMAL_RESULTS),
            patch("server.save_correct_answers", side_effect=OSError("disk full")),
            patch("server._save_score"),
        ):
            resp = client.post("/api/evaluate", json=self._payload())
        assert resp.status_code == 200
        assert "score" in resp.json()


class TestGenerateHistoryFailure:
    def test_save_history_failure_still_returns_exam(self):
        """A disk error in save_exam_to_history must not prevent the exam from being returned."""
        with (
            patch("server._get_client", return_value=MagicMock()),
            patch("server.load_notebooks", return_value="content"),
            patch("server.load_history", return_value=[]),
            patch("server.generate_exam", return_value=MINIMAL_EXAM),
            patch("server.save_exam_to_history", side_effect=OSError("disk full")),
        ):
            resp = client.post("/api/generate")
        assert resp.status_code == 200
        assert "mcq" in resp.json()


# ── Root / static ─────────────────────────────────────────────────────────────

class TestRoot:
    def test_root_returns_html(self):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]

    def test_root_contains_pyxam_title(self):
        resp = client.get("/")
        assert b"Pyxam" in resp.content
