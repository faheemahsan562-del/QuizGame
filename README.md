# Python OOP Quiz Game

A desktop Quiz Game built with **pure Python OOP logic** strictly separated from a **Tkinter GUI frontend**. Zero third-party packages are required — everything uses the Python standard library.

## Project Structure

```text
QuizGame/
├── models.py          # Pure OOP domain models (ABC, subclasses, Player, AnswerRecord)
├── repository.py      # Data layer (QuestionBank factory, LeaderboardManager JSON storage)
├── engine.py          # Pure game controller (QuizSession, QuizSettings, scoring, lifelines)
├── ui.py              # Tkinter frontend (screens & widgets only; zero quiz rules)
├── main.py            # Application entry point
├── questions.json     # 36 curated questions across 4 categories & 3 difficulties
└── tests_logic.py     # Unit tests for the logic layer (runs without tkinter)
```

## OOP Concepts Demonstrated

| Concept | Where It Lives |
| --- | --- |
| **Abstraction** | `Question(ABC)` in `models.py` defines abstract methods `get_options()`, `check_answer()`, and `question_type`. |
| **Inheritance** | `MultipleChoiceQuestion`, `TrueFalseQuestion`, and `ShortAnswerQuestion` inherit from `Question`; all GUI screens inherit from `BaseScreen(tk.Frame)`. |
| **Polymorphism** | `QuizSession` and `QuizScreen` interact with any `Question` subclass through the shared interface while handling MCQs, True/False, and Short Answer inputs differently. |
| **Encapsulation** | Private attributes (`_score`, `_text`, `_answer`, `_streak`, etc.) are guarded behind read-only `@property` getters and controlled mutator methods. |
| **Composition** | `QuizSession` composes a `Player`, a `QuestionBank`, a list of `Question` objects, and immutable `AnswerRecord` entries. |
| **Factory Pattern** | `QuestionBank._create_question()` instantiates the matching `Question` subclass from JSON records. |

## Architecture Separation

```text
  ui.py (Tkinter)  ──calls──►  engine.py (QuizSession)  ──uses──►  models.py
        │                                │
        └────────────uses────────────────┴────────►  repository.py  ──►  questions.json / leaderboard.json
```

You can swap out `ui.py` for a CLI, Flask/FastAPI web app, or PyQt GUI without changing a single line of `models.py`, `repository.py`, or `engine.py`.

## Features

- 3 question types: **Multiple Choice**, **True / False**, and **Short Answer** (with alias matching)
- Category & Difficulty filtering with live available question count
- Countdown timer per question with speed bonus & streak bonus scoring
- **50/50 Hint** lifeline (2 uses per quiz) and **Skip Question**
- Keyboard shortcuts (`1–4` for options, `Enter` to submit / advance)
- End-of-quiz **Grade**, **Category Breakdown**, **Full Answer Review**, and persistent **Top 10 Leaderboard**

## Setup & Running

If Python is not yet installed on Windows, install Python 3.12+ (which includes `tkinter`):

```powershell
winget install Python.Python.3.12
```

Then run the game from `d:\Projects\QuizGame`:

```powershell
cd d:\Projects\QuizGame
python main.py
```

Run the pure-logic unit tests (no GUI required):

```powershell
python -m unittest tests_logic.py -v
```
