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


def _collect_known_concepts(history: list[dict]) -> set[str]:
    """Extract all concept slugs from history to seed the normalization set."""
    return {
        c.get("slug", "")
        for entry in history
        for c in entry.get("concepts", [])
        if isinstance(c, dict) and c.get("slug")
    }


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
    history = load_history(path)
    known_concepts = _collect_known_concepts(history)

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

    concepts: list[dict] = []
    for q in exam.get("mcq", []) + exam.get("code", []):
        raw = q.get("concept", "").strip()
        if raw:
            slug = normalize_concept(raw, known_concepts)
            concepts.append({"slug": slug, "subject": q.get("subject", "")})

    entry = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "questions": mcq_fingerprints + code_fingerprints,
        "concepts": concepts,
        "mastered": [],
        "mastered_concepts": [],
    }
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
    known_concepts = _collect_known_concepts(history)

    mastered: list[str] = []
    mastered_concepts: list[dict] = []

    for q, r in zip(exam.get("mcq", []), mcq_results):
        if r.get("correct") is True:
            fingerprint = (
                (q["question"] + "\n" + q["code_snippet"]).strip()
                if q.get("code_snippet", "").strip()
                else q["question"]
            )
            mastered.append(fingerprint)
            raw = q.get("concept", "").strip()
            if raw:
                slug = normalize_concept(raw, known_concepts)
                mastered_concepts.append({"slug": slug, "subject": q.get("subject", "")})

    for q, r in zip(exam.get("code", []), code_results):
        if r.get("score", 0) >= 8:
            mastered.append(q.get("subject", "") + "\n" + q.get("prompt", ""))
            raw = q.get("concept", "").strip()
            if raw:
                slug = normalize_concept(raw, known_concepts)
                mastered_concepts.append({"slug": slug, "subject": q.get("subject", "")})

    history[-1]["mastered"] = mastered
    history[-1]["mastered_concepts"] = mastered_concepts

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


def build_mastered_concepts(history: list[dict]) -> list[str]:
    """Return a deduplicated list of mastered concept slugs across all history entries."""
    seen: set[str] = set()
    result: list[str] = []
    for entry in history:
        for c in entry.get("mastered_concepts", []):
            slug = c.get("slug", "") if isinstance(c, dict) else str(c)
            if slug and slug not in seen:
                seen.add(slug)
                result.append(slug)
    return result


_EXAM_TOPICS = [
    "Variables & Data Types",
    "Data Structures",
    "Control Flow",
    "Pandas A",
    "Pandas B",
    "Matplotlib",
]


def compute_difficulty_targets(history: list[dict]) -> dict[str, str]:
    """Return a per-topic difficulty directive based on concept mastery ratios.

    Ratio thresholds: <40% → easy and medium, 40-70% → medium and hard, ≥70% → hard only.
    Topics with no history default to 'easy and medium'.
    """
    seen: dict[str, set[str]] = {t: set() for t in _EXAM_TOPICS}
    mastered: dict[str, set[str]] = {t: set() for t in _EXAM_TOPICS}

    for entry in history:
        for c in entry.get("concepts", []):
            if isinstance(c, dict):
                topic, slug = c.get("subject", ""), c.get("slug", "")
                if topic in seen and slug:
                    seen[topic].add(slug)
        for c in entry.get("mastered_concepts", []):
            if isinstance(c, dict):
                topic, slug = c.get("subject", ""), c.get("slug", "")
                if topic in mastered and slug:
                    mastered[topic].add(slug)

    targets: dict[str, str] = {}
    for topic in _EXAM_TOPICS:
        total = len(seen[topic])
        if total == 0:
            targets[topic] = "easy and medium"
        else:
            ratio = len(mastered[topic]) / total
            if ratio >= 0.70:
                targets[topic] = "hard only"
            elif ratio >= 0.40:
                targets[topic] = "medium and hard"
            else:
                targets[topic] = "easy and medium"
    return targets


def compute_difficulty_distribution(history: list[dict]) -> tuple[int, int, int]:
    """Return (easy, medium, hard) MCQ counts based on overall concept mastery.

    Uses concept-level mastery to compute the ratio.
    Thresholds: <30% → (6,10,4), 30-60% → (4,9,7), 60-80% → (2,8,10), ≥80% → (0,5,15).
    """
    seen: set[str] = set()
    mastered: set[str] = set()

    for entry in history:
        for c in entry.get("concepts", []):
            if isinstance(c, dict):
                slug, subject = c.get("slug", ""), c.get("subject", "")
                if slug:
                    seen.add(f"{subject}:{slug}")
        for c in entry.get("mastered_concepts", []):
            if isinstance(c, dict):
                slug, subject = c.get("slug", ""), c.get("subject", "")
                if slug:
                    mastered.add(f"{subject}:{slug}")

    if not seen:
        return (6, 10, 4)

    ratio = len(mastered) / len(seen)
    if ratio >= 0.80:
        return (0, 5, 15)
    elif ratio >= 0.60:
        return (2, 8, 10)
    elif ratio >= 0.30:
        return (4, 9, 7)
    return (6, 10, 4)
