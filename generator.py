import json
from pathlib import Path
import anthropic
from evaluator import run_code
from history import (
    build_exclusion_list,
    build_mastered_concepts,
    compute_difficulty_targets,
    compute_difficulty_distribution,
)

SUBJECTS_DIR = Path(__file__).parent / "Subjects"


def load_notebooks(subjects_dir: Path = SUBJECTS_DIR) -> str:
    """Read all .ipynb files in subjects_dir and return concatenated text.

All cell types (markdown, code, raw) are included; empty cells are skipped.
Returns an empty string if subjects_dir does not exist or all files fail to parse.
"""
    if not subjects_dir.exists():
        return ""
    parts = []
    for nb_path in sorted(subjects_dir.glob("*.ipynb")):
        try:
            with open(nb_path, encoding="utf-8", errors="replace") as f:
                nb = json.load(f)
        except Exception:
            continue
        parts.append(f"=== {nb_path.stem} ===")
        for cell in nb.get("cells", []):
            src = "".join(cell.get("source", []))
            if src.strip():
                parts.append(src)
    return "\n\n".join(parts)


_GENERATION_PROMPT = """You are an expert Python instructor generating exam questions for this specific course.

═══════════════════════════════════════════════════════
COURSE SCOPE — questions must ONLY test concepts listed here. Do NOT introduce anything outside this list.
═══════════════════════════════════════════════════════

VARIABLES & DATA TYPES:
Variable assignment; int/float/str/bool; type(), int(), float(), str() conversions;
arithmetic operators (+, -, *, /, //, %, **); string indexing s[0]/s[-1];
string slicing s[1:4] / s[::-1]; len(), count(), upper(), lower(), join(), split();
f-strings and concatenation with str(); multi-line strings with \\n;
variable swap p,q=q,p; input() + int(input())

DATA STRUCTURES:
List: create, index, mutate, append(), pop(index), count(), sorted(reverse=True),
  join/split, nested list [row][col]
Tuple: create, index, immutability → TypeError on assignment
Set: create {}, add(), uniqueness, frozenset() → AttributeError on .add()
Dict: create, access by key, mutate value, update({k:v}), pop(key), .keys(), .values(),
  dict comprehension {k: v for k in ...}
Range: range(n), range(start, stop, step), list(range())

BUILT-IN FUNCTIONS:
sorted(), len(), abs(), max(), min(), round(n, decimals), sum(), pow(base, exp),
zip(l1, l2), eval(), help(), any(), all(), enumerate(), type()

CONTROL FLOW:
if / elif / else; nested if; for loop over list / string / range;
for with break / continue / pass; while loop with break / continue;
in / not in; ternary: x if cond else y; nested ternary;
any() / all() with generator expressions;
enumerate() in for; zip() in for;
dict comprehension; list comprehension

PANDAS:
pd.read_csv() with encoding=; df[['col1','col2']]; df.rename(columns={...});
df['new'] = df['a'] + df['b'] or df['col'] * scalar;
df.drop_duplicates(); df[df['col'] == val]; df[df['col'] > val];
df[df['col'].between(lo, hi)]; df[~df['col'].between(...)];
df[df['col'].isin([...])]; df[~df['col'].isin([...])];
multi-condition with & and |; df[df['col'].str.endswith('x')];
df[df['col'].str.startswith(('A','B'))]; df[df['col'].str.contains('pat')];
df[df['col'].isnull()]; df[~df['col'].isnull()];
df.sort_values(by=, ascending=); df.head(n); df.iloc[n]; df.loc[cond]
PANDAS AGGREGATION (valid for any Pandas A or Pandas B slot):
df.groupby('col')['col2'].mean()/sum()/count()/max()/min();
df.groupby('col').agg({'col2': 'sum', 'col3': 'mean'});
df['col'].value_counts();
df.groupby(['col1', 'col2']).size();
Results must be printed with print(). Pandas A or B may be an aggregation question.

MATPLOTLIB:
plt.plot(x,y,c=,ls=,label=); plt.scatter(x,y,c=); plt.bar(keys,vals);
plt.hist(data,bins=,edgecolor=,alpha=); plt.pie(sizes,labels=,autopct='%1.1f%%');
plt.title()/xlabel()/ylabel()/legend()/grid(True);
plt.axis([xmin,xmax,ymin,ymax]);
plt.subplot(r,c,i); fig,ax=plt.subplots(r,c,figsize=()); ax.plot()/ax.set_title()/plt.suptitle();
plt.text(x,y,s,rotation=,ha=,va=); plt.savefig();
np.linspace(start,stop,n); np.random.rand(n)/randn(n)/normal(mu,sigma,n);
np.sin(x)/np.cos(x)/np.pi

DO NOT test: lambda, OOP/classes, decorators, generators (yield), file I/O,
try/except, regex beyond the .str methods listed above, NumPy array math.

═══════════════════════════════════════════════════════
SETUP CODE RULES — required for Pandas and Matplotlib questions
═══════════════════════════════════════════════════════
Every Pandas A, Pandas B, and Matplotlib code question MUST include a non-empty setup_code field:
  a) All required imports (import pandas as pd / import matplotlib.pyplot as plt / import numpy as np)
  b) A comment naming the Northwind dataset (e.g. # Northwind Products / Employees / Customers)
  c) A df = pd.DataFrame({...}) with 4–6 rows using Northwind-style columns,
     OR named data variables (Python lists/dicts) for pure Matplotlib questions
  - solution_code must NOT redefine any variable already declared in setup_code
  - prompt must reference the exact column and variable names declared in setup_code
  - For aggregation + plot questions: setup_code provides the raw DataFrame;
    the prompt tells the student to aggregate it and then plot the result
Variables & Data Types, Data Structures, Control Flow: use "" (empty string) for setup_code

═══════════════════════════════════════════════════════
PANDAS DATA STYLE — always use Northwind-style column names & small inline DataFrames
═══════════════════════════════════════════════════════
Use these column names where realistic:
  Products: ProductID, ProductName, UnitPrice, UnitsInStock, UnitsOnOrder, CategoryID, Discontinued
  Customers: CustomerID, CompanyName, ContactName, City, Country, Region, Phone
  Employees: EmployeeID, FirstName, LastName, BirthDate, HireDate, City, Country, Region, ReportsTo
  Orders: OrderID, CustomerID, EmployeeID, Freight, ShipCity
  Salary exercises: EmployeeID, Salary, Salary_after_bonus

Always create DataFrames from dicts with 4–6 rows, not from CSV files.
Example Pandas A exercise: create computed column (UnitPrice * 1.2), rename, select columns.
Example Pandas B exercise: filter with multi-condition, sort, use .isin() or .str.contains().

═══════════════════════════════════════════════════════
LECTURER MCQ TRAP PATTERNS — include at least 4 of these traps across the 20 MCQs
═══════════════════════════════════════════════════════
1. Reference vs copy: b = a shares reference → mutating b changes a; b = a.copy() does not
2. append vs extend: list.append([5,6]) adds ONE element (a nested list), len += 1; extend adds elements individually
3. Single-element tuple syntax: (x,) is a tuple; (x) is just parentheses around x
4. Set uniqueness: {1,2,2,3,3,4} has len == 4, not 6
5. frozenset immutability: frozenset.add() raises AttributeError
6. Dict pop(key): removes AND returns the value; raises KeyError if key missing (without default)
7. Slicing returns a NEW object; does not modify original
8. plt.text() parameter names: 'x' = horizontal position, 'rotation' = degrees, ha/va for alignment
9. Passing the same ax= object to multiple .plot() calls shares the coordinate system

═══════════════════════════════════════════════════════
EXAM FORMAT — match the real exam structure exactly
═══════════════════════════════════════════════════════
Code questions must cover these 6 subjects in order:
  1. Variables & Data Types  2. Data Structures  3. Control Flow
  4. Pandas A (column ops, computed columns, or aggregation)
  5. Pandas B (filtering, sorting, string ops, or aggregation)
  6. Matplotlib

Code question style mirrors real exams:
  - prompt field: one clear task sentence ending with ":"
  - expected_output: the exact printed output the student must reproduce
  - solution_code: clean, working code using only concepts from the course scope above

MCQ subjects: spread across all 6 topic areas (no topic should have more than 5 MCQs).

Requirements:
- Exactly 20 multiple choice questions, each with 4 options (A/B/C/D) and one correct answer
- Exactly 6 code writing questions

MCQ QUESTION TYPE DISTRIBUTION — follow this breakdown across the 20 questions:
- 6 code output/behavior: show a snippet → ask what it prints/returns/evaluates to
- 7 theory and concept: definitions, properties, when to use X vs Y — NO code snippet
- 4 error and exception: which raises an error, what error type, common pitfalls
- 3 best practice: preferred approach, trade-offs between two options

Theory question examples (no code snippet):
- "What does the immutable property of tuples mean?"
- "What is the main difference between append() and extend() on a list?"
- "Which pandas method removes duplicate rows from a DataFrame?"
- "What parameter in plt.hist() controls the number of bins?"

VARIETY RULES:
- Each question tests a DIFFERENT specific concept, function, or scenario
- Do NOT generate two questions testing the same method or operator
- Difficulty distribution and per-topic targets are injected at runtime in the sections below.

For MCQ questions involving code (output prediction, error detection):
- Put code in "code_snippet" (use \\n for newlines)
- "question" is a clean sentence: "What does the following code output?"
For purely conceptual MCQs, omit "code_snippet" or set it to ""

Return ONLY valid JSON — no markdown fences, no extra text — in this exact structure:
{
  "mcq": [
    {
      "subject": "<subject name>",
      "concept": "<hyphenated-slug naming the single specific concept tested, e.g. list-append-vs-extend>",
      "question": "<question text>",
      "code_snippet": "<Python code to display using \\n for newlines, or empty string>",
      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
      "correct": "<A|B|C|D>"
    }
  ],
  "code": [
    {
      "subject": "<subject name>",
      "concept": "<hyphenated-slug naming the single specific concept tested, e.g. dataframe-groupby-mean>",
      "prompt": "<one clear task sentence referencing the exact variables/columns in setup_code>",
      "setup_code": "<imports + DataFrame/data definition, or empty string for non-Pandas/Matplotlib>",
      "expected_output": "<exact string the code should print, without trailing newline>",
      "solution_code": "<working Python code that uses setup_code variables and prints expected_output>"
    }
  ]
}"""


def _fix_mcq_code_answers(mcq_list: list[dict]) -> None:
    """Execute each MCQ code snippet and reconcile the correct answer with actual output."""
    for q in mcq_list:
        snippet = q.get("code_snippet", "").strip()
        if not snippet:
            continue

        if not q.get("options"):
            continue

        output, success = run_code(snippet)
        if not success:
            continue

        actual = output
        if not actual:          # snippet ran but produced no output — skip
            continue
        correct_letter = q.get("correct", "A")

        if q["options"].get(correct_letter, "").strip() == actual:
            continue

        for letter, text in q["options"].items():
            if text.strip() == actual:
                q["correct"] = letter
                break
        else:
            q["options"][correct_letter] = actual


def _fix_code_expected_outputs(code_list: list[dict]) -> None:
    """Run each code question's solution_code and sync expected_output to actual output."""
    for q in code_list:
        solution = q.get("solution_code", "").strip()
        if not solution:
            continue

        setup = q.get("setup_code", "")
        full_code = (setup + "\n" + solution).strip() if setup else solution
        output, success = run_code(full_code)
        if not success:
            continue

        if q.get("expected_output", "") != output:
            q["expected_output"] = output


def _validate_mcq_structure(mcq_list: list[dict]) -> bool:
    """Return False if any MCQ has an invalid correct letter or an empty option text."""
    valid_letters = {"A", "B", "C", "D"}
    for q in mcq_list:
        if q.get("correct") not in valid_letters:
            return False
        options = q.get("options", {})
        if not all(options.get(letter, "").strip() for letter in valid_letters):
            return False
    return True


def generate_exam(
    notebook_text: str,
    client: anthropic.Anthropic,
    history: list[dict] | None = None,
) -> dict:
    """Call Claude to generate a 26-question exam from notebook content.

    Retries once on malformed JSON. Raises ValueError after two failures.
    """
    history_section = ""
    if history:
        exclusions = build_exclusion_list(history)
        if exclusions:
            exclusion_lines = "\n".join(f"- {q}" for q in exclusions)
            history_section += (
                "\nMASTERED QUESTIONS — do not repeat these or very close variants.\n"
                "You MAY revisit the same topics from a different angle:\n"
                f"{exclusion_lines}\n"
            )

        mastered_concepts = build_mastered_concepts(history)
        if mastered_concepts:
            concept_lines = "\n".join(f"- {c}" for c in mastered_concepts)
            history_section += (
                "\nMASTERED CONCEPTS — do not generate questions for any of these:\n"
                f"{concept_lines}\n"
            )

        targets = compute_difficulty_targets(history)
        target_lines = "\n".join(f"- {topic}: {level}" for topic, level in targets.items())
        history_section += (
            "\nDIFFICULTY TARGETS — use the specified level for each topic:\n"
            f"{target_lines}\n"
        )

        easy, medium, hard = compute_difficulty_distribution(history)
        history_section += (
            f"\nDIFFICULTY DISTRIBUTION — for this session's 20 MCQs:\n"
            f"- Easy: {easy}, Medium: {medium}, Hard: {hard}\n"
        )

    for _ in range(2):
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=8000,
            messages=[{
                "role": "user",
                "content": _GENERATION_PROMPT + history_section + "\nCourse material:\n" + notebook_text,
            }],
        )
        text = response.content[0].text.strip()
        if text.startswith("```"):
            lines_list = text.split("\n")
            text = "\n".join(lines_list[1:-1])
        try:
            exam = json.loads(text)
            if len(exam.get("mcq", [])) == 20 and len(exam.get("code", [])) == 6:
                if not _validate_mcq_structure(exam["mcq"]):
                    continue
                _fix_mcq_code_answers(exam["mcq"])
                _fix_code_expected_outputs(exam["code"])
                return exam
        except json.JSONDecodeError:
            pass
    raise ValueError("Claude returned invalid exam JSON after 2 attempts")
