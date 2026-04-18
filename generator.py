import json
from pathlib import Path

SUBJECTS_DIR = Path(__file__).parent / "Subjects"


def load_notebooks(subjects_dir: Path = SUBJECTS_DIR) -> str:
    """Read all .ipynb files in subjects_dir and return concatenated text."""
    if not subjects_dir.exists():
        return ""
    parts = []
    for nb_path in sorted(subjects_dir.glob("*.ipynb")):
        try:
            with open(nb_path, encoding="utf-8", errors="replace") as f:
                nb = json.load(f)
        except Exception:
            continue
        parts.append(f"\n\n=== {nb_path.stem} ===")
        for cell in nb.get("cells", []):
            src = "".join(cell.get("source", []))
            if src.strip():
                parts.append(src)
    return "\n".join(parts)
