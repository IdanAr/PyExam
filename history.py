import difflib
import json
import random
import time
from datetime import datetime
from pathlib import Path

HISTORY_PATH = Path(__file__).parent / "question_history.json"
MAX_HISTORY = 10


def normalize_concept(tag: str, known_concepts: set[str], threshold: float = 0.8) -> str:
    """Normalize a concept slug and resolve it to the nearest canonical form if close enough.

    Mutates known_concepts by adding the normalized tag when no match is found.
    """
    normalized = tag.lower().strip().replace(" ", "-").replace("_", "-")
    matches = difflib.get_close_matches(normalized, known_concepts, n=1, cutoff=threshold)
    if matches:
        return matches[0]
    known_concepts.add(normalized)
    return normalized


def load_history(path: Path = HISTORY_PATH) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list) and all(isinstance(e, dict) for e in data):
            return data
        return []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_exam_to_history(exam: dict, path: Path = HISTORY_PATH) -> None:
    mcq_fingerprints = [
        (q["question"] + "\n" + q["code_snippet"]).strip()
        if q.get("code_snippet", "").strip()
        else q["question"]
        for q in exam.get("mcq", [])
        if q.get("question")
    ]
    code_fingerprints = [
        q.get("subject", "") + "\n" + q.get("prompt", "")
        for q in exam.get("code", [])
        if q.get("prompt")
    ]
    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": mcq_fingerprints + code_fingerprints,
        "concepts": [],
        "mastered": [],
        "mastered_concepts": [],
    }
    history = load_history(path)
    history.append(entry)
    history = history[-MAX_HISTORY:]
    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        for attempt in range(3):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def save_correct_answers(
    exam: dict,
    mcq_results: list[dict],
    code_results: list[dict],
    path: Path = HISTORY_PATH,
) -> None:
    history = load_history(path)
    if not history:
        return

    mastered = []
    for q, r in zip(exam.get("mcq", []), mcq_results):
        if r.get("correct") is True:
            fingerprint = (
                (q["question"] + "\n" + q["code_snippet"]).strip()
                if q.get("code_snippet", "").strip()
                else q["question"]
            )
            mastered.append(fingerprint)
    for q, r in zip(exam.get("code", []), code_results):
        if r.get("score", 0) >= 8:
            mastered.append(q.get("subject", "") + "\n" + q.get("prompt", ""))

    history[-1]["mastered"] = mastered

    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        for attempt in range(3):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def build_exclusion_list(history: list[dict], shuffle_factor: float = 0.2) -> list[str]:
    """Return mastered question fingerprints for the exclusion prompt section.

    Failed questions (seen but not mastered) are intentionally omitted so Claude
    can naturally revisit them. shuffle_factor controls what fraction of mastered
    questions are withheld to allow occasional reinforcement of known topics.
    """
    shuffle_factor = max(0.0, min(1.0, shuffle_factor))

    seen: set[str] = set()
    all_mastered: list[str] = []
    for entry in history:
        for q in entry.get("mastered", []):
            if q not in seen:
                seen.add(q)
                all_mastered.append(q)

    if not all_mastered or shuffle_factor >= 1.0:
        return []

    keep_count = round(len(all_mastered) * (1 - shuffle_factor))
    if keep_count <= 0:
        return []
    return random.sample(all_mastered, keep_count)
