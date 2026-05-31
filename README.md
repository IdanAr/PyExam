<!-- PROJECT LOGO -->
<p align="center">
  <img src="https://upload.wikimedia.org/wikipedia/commons/c/c3/Python-logo-notext.svg" alt="Pyxam Logo" width="120" height="120">
</p>

<h1 align="center">Pyxam</h1>

<p align="center">
  An AI-powered Python exam platform that generates, administers, and grades personalized exams — adapting to your skill level over time.<br><br>
  <a href="#about-the-project">About</a>
  ·
  <a href="https://github.com/IdanAr/PyExam/issues">Report Bug</a>
  ·
  <a href="https://github.com/IdanAr/PyExam/issues">Request Feature</a>
</p>

---
<br></br>

## Table of Contents

- [About The Project](#about-the-project)
- [Features](#features)
- [How It Works](#how-it-works)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Code Examples](#code-examples)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [To-Do List](#to-do-list)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)
- [Acknowledgments](#acknowledgments)

---
<br></br>

## About The Project

> Pyxam is a local AI exam platform built for Python learners. It reads your course notebooks, generates a fresh 26-question exam on demand, lets you answer MCQs and write real code, and grades everything automatically — giving you per-question feedback and a score out of 100.

What makes Pyxam different: it **remembers**. After each session, it tracks which concepts you've mastered and which you haven't. The next exam it generates is harder where you're strong, and revisits topics where you're still shaky. The more you use it, the smarter and more targeted it gets.

<div style="background: #272822; color: #f8f8f2; padding: 12px 16px; border-radius: 8px;">
  <b>🛠 Technologies:</b> Python · FastAPI · Anthropic Claude API · Jupyter Notebooks · Pandas · Matplotlib · Pytest
</div>

---
<br></br>

## Features

- [x] **AI-generated exams** — Claude reads your course notebooks and writes 20 MCQs + 6 code challenges, fresh every time
- [x] **Adaptive difficulty** — question difficulty and topic focus automatically shift based on your session history
- [x] **Concept mastery tracking** — mastered concepts are excluded from future exams (with occasional reinforcement); weak spots are revisited
- [x] **Live code execution** — your code answers are actually run in an isolated subprocess; grading is based on real output, not pattern matching
- [x] **AI grading with feedback** — Claude evaluates your code submissions and explains what went wrong and how to fix it
- [x] **Score history & stats** — session-by-session breakdown: questions seen, mastery rate, average score
- [x] **Clean browser UI** — single-page FastAPI + HTML frontend, no Jupyter clutter
- [x] **Exam quality safeguards** — generated MCQ answers are auto-validated by executing code snippets; wrong answer keys are corrected before the exam reaches you
- [ ] Timed exam mode _(coming soon)_
- [ ] Cloud deployment _(coming soon)_

---
<br></br>

## How It Works

```
1. Generate  →  Claude reads all .ipynb notebooks in Subjects/
                and writes a 26-question exam in JSON format

2. Validate  →  Code snippets in MCQs are executed; answer keys are
                auto-corrected if Claude's output doesn't match

3. Answer    →  You answer 20 MCQs (A/B/C/D) and write code for 6
                prompts in the browser UI

4. Grade     →  Your code runs in an isolated subprocess; Claude
                evaluates all answers and returns a score + feedback

5. Learn     →  Mastered concepts are saved to history; next exam
                adapts difficulty and avoids repeated questions
```

---
<br></br>

## Getting Started

### Prerequisites

- Python >= 3.10
- pip
- An [Anthropic API key](https://console.anthropic.com/)

### Installation

```bash
git clone https://github.com/IdanAr/PyExam.git
cd PyExam
pip install -r requirements.txt
```

### Configure your API key

Copy the example env file and add your key:

```bash
cp .env.example .env
```

Edit `.env`:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

---
<br></br>

## Usage

### Launch the Pyxam web app

```bash
uvicorn server:app --reload
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

### What happens next

1. Click **Generate Exam** — Pyxam calls Claude and builds a fresh 26-question exam from your notebooks
2. Answer the 20 multiple choice questions and write code for the 6 code challenges
3. Click **Submit** — your answers are graded instantly
4. Review your score, per-question feedback, and mastery stats

### Alternative: Voila (legacy notebook UI)

```bash
voila exam.ipynb
# → http://localhost:8866
```

---
<br></br>

## Code Examples

**Generate an exam programmatically:**

```python
import anthropic
from generator import generate_exam, load_notebooks
from history import load_history

client = anthropic.Anthropic(api_key="your-key")
notebook_text = load_notebooks()
history = load_history()

exam = generate_exam(notebook_text, client, history)
print(f"Generated {len(exam['mcq'])} MCQs and {len(exam['code'])} code questions")
```

**Evaluate answers and get a score:**

```python
from evaluator import evaluate_exam

mcq_answers = {0: "B", 1: "A", 2: "C"}   # question index → A/B/C/D
code_answers = {0: "print('hello')", 1: "x = [1,2,3]\nprint(x)"}

results = evaluate_exam(exam, mcq_answers, code_answers, client)
print(f"Score: {results['score']}/100")
```

---
<br></br>

## Project Structure

```text
PyExam/
├── Subjects/                        # Course notebooks (read-only source material)
│   ├── Variables & Data Types.ipynb
│   ├── Data Structures.ipynb
│   ├── Control_Flow.ipynb
│   ├── Pandas 1.ipynb ... Pandas 4.ipynb
│   ├── Matplotlib 1.ipynb
│   ├── Exam_1_Solutions.ipynb ... Exam_4_Solutions.ipynb
│   └── ...
├── tests/                           # Pytest test suite
│   ├── test_generator.py
│   ├── test_evaluator.py
│   ├── test_history.py
│   └── test_server.py
├── docs/                            # Design specs and implementation plans
├── server.py                        # FastAPI backend — REST API + static file serving
├── generator.py                     # Reads notebooks, calls Claude, produces exam JSON
├── evaluator.py                     # Executes user code, calls Claude, returns score
├── history.py                       # Session tracking, mastery detection, difficulty tuning
├── exam.ipynb                       # Legacy Voila entry point
├── Pyxam.html                       # Frontend single-page app
├── question_history.json            # Persistent session history (auto-managed)
├── requirements.txt
├── .env.example
└── start_exam_prep.bat              # Windows one-click launcher
```

---
<br></br>

## Tech Stack

| Layer | Technology |
|---|---|
| AI generation & grading | [Anthropic Claude API](https://docs.anthropic.com/) (`claude-sonnet-4-5` for generation, `claude-haiku-4-5` for grading) |
| Backend | [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/) |
| Code execution | Python `subprocess` (isolated, 10s timeout) |
| Frontend | Vanilla HTML/CSS/JS (`Pyxam.html`) |
| Data science topics | Pandas, Matplotlib, NumPy |
| Testing | [Pytest](https://pytest.org/) |
| Environment | [python-dotenv](https://pypi.org/project/python-dotenv/) |

---
<br></br>

## To-Do List

- [x] AI exam generation from course notebooks
- [x] Adaptive difficulty based on session history
- [x] Concept mastery tracking and deduplication
- [x] Live code execution and AI grading
- [x] FastAPI REST backend + single-page frontend
- [x] Pytest test suite (generator, evaluator, history, server)
- [ ] Timed exam mode with countdown
- [ ] Detailed per-topic performance charts
- [ ] Cloud deployment (Railway / Render)
- [ ] Support for additional programming topics beyond the current 6

---
<br></br>

## Contributing

Contributions are **welcome**! Please fork the repo, create a feature branch, and open a pull request. For major changes, open an issue first to discuss what you'd like to change.

---
<br></br>

## License

Distributed under the MIT License. See `LICENSE` for more information.

---
<br></br>

## Contact

**Idan Rebel** — [idan.rbel@gmail.com](mailto:idan.rbel@gmail.com)  
Project Link: [https://github.com/IdanAr/PyExam](https://github.com/IdanAr/PyExam)

---
<br></br>

## Acknowledgments

- [Anthropic Claude](https://www.anthropic.com/) — AI backbone for question generation and grading
- [FastAPI](https://fastapi.tiangolo.com/)
- [Pandas](https://pandas.pydata.org/)
- [Matplotlib](https://matplotlib.org/)
- [Python](https://www.python.org/)

---
