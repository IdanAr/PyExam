"""Pyxam API server — FastAPI backend for the Pyxam frontend."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from evaluator import evaluate_exam
from generator import generate_exam, load_notebooks
from history import (
    HISTORY_PATH,
    load_history,
    save_correct_answers,
    save_exam_to_history,
)

app = FastAPI(title="Pyxam API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_ROOT = Path(__file__).parent


def _get_client() -> anthropic.Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=api_key)


def _save_score(score: int) -> None:
    history = load_history()
    if not history:
        return
    history[-1]["score"] = score
    tmp = HISTORY_PATH.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        for attempt in range(3):
            try:
                tmp.replace(HISTORY_PATH)
                break
            except PermissionError:
                import time
                if attempt == 2:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


# ── Static files ──────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return FileResponse(str(_ROOT / "Pyxam.html"))


# ── API ───────────────────────────────────────────────────────────────────────

@app.get("/api/history")
async def get_history():
    """Return session history and aggregate stats."""
    history = load_history()
    sessions = []
    for entry in history:
        sessions.append({
            "generated_at": entry.get("generated_at", ""),
            "total_questions": len(entry.get("questions", [])),
            "mastered": len(entry.get("mastered", [])),
            "score": entry.get("score"),
        })

    total_seen = sum(len(e.get("questions", [])) for e in history)
    total_mastered = sum(len(e.get("mastered", [])) for e in history)
    scores = [e["score"] for e in history if e.get("score") is not None]
    avg_score = round(sum(scores) / len(scores)) if scores else None
    mastery_rate = round(total_mastered / total_seen * 100) if total_seen > 0 else 0

    return {
        "sessions": sessions,
        "stats": {
            "sessions_count": len(history),
            "total_questions_seen": total_seen,
            "avg_score": avg_score,
            "mastery_rate": mastery_rate,
        },
    }


@app.post("/api/generate")
async def generate():
    """Generate a new 26-question exam from course notebooks."""
    client = _get_client()
    notebook_text = load_notebooks()
    if not notebook_text:
        raise HTTPException(status_code=422, detail="No course notebooks found in Subjects/")
    history = load_history()
    try:
        exam = generate_exam(notebook_text, client, history)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    try:
        save_exam_to_history(exam)
    except Exception:
        pass
    return exam


class EvaluateRequest(BaseModel):
    exam: dict
    mcq_answers: dict[str, str]
    code_answers: dict[str, str]


@app.post("/api/evaluate")
async def evaluate(req: EvaluateRequest):
    """Evaluate a submitted exam and save results to history."""
    client = _get_client()
    try:
        mcq = {int(k): v for k, v in req.mcq_answers.items()}
        code = {int(k): v for k, v in req.code_answers.items()}
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=422, detail=f"Answer keys must be integers: {e}")
    try:
        results = evaluate_exam(req.exam, mcq, code, client)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    try:
        save_correct_answers(req.exam, results["mcq_results"], results["code_results"])
        _save_score(results["score"])
    except Exception:
        pass
    return results
