"""Data access layer for loading questions and persisting the leaderboard.

Demonstrates:
- Factory Pattern: QuestionBank instantiates the right Question subclass
- Encapsulation: File I/O and validation are isolated from business & UI logic
"""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Dict, List, Optional

from models import (
    Difficulty,
    MultipleChoiceQuestion,
    Question,
    ShortAnswerQuestion,
    TrueFalseQuestion,
)

ALL_OPTION = "All"


class QuestionBank:
    """Loads, validates, and filters polymorphic Question instances."""

    def __init__(self, json_path: Optional[Path] = None) -> None:
        self._path = Path(json_path) if json_path else Path(__file__).parent / "questions.json"
        self._questions: List[Question] = []
        self.load()

    def load(self) -> None:
        """Read questions from JSON file and construct Question objects."""
        if not self._path.exists():
            raise FileNotFoundError(f"Question file not found: {self._path}")

        with self._path.open("r", encoding="utf-8") as file:
            raw_data = json.load(file)

        if not isinstance(raw_data, list):
            raise ValueError("questions.json must contain a JSON array of question objects.")

        loaded: List[Question] = []
        for idx, item in enumerate(raw_data, start=1):
            try:
                loaded.append(self._create_question(item))
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid question entry at index {idx}: {exc}") from exc

        if not loaded:
            raise ValueError("Question bank cannot be empty.")

        self._questions = loaded

    @staticmethod
    def _create_question(data: dict) -> Question:
        """Factory method returning the concrete Question subclass."""
        if not isinstance(data, dict):
            raise TypeError("Each question entry must be a JSON object.")

        q_type = str(data.get("type", "mcq")).strip().lower()
        text = str(data["question"])
        answer = str(data["answer"])
        category = str(data.get("category", "General"))
        difficulty = Difficulty.from_string(str(data.get("difficulty", "Medium")))
        explanation = str(data.get("explanation", ""))

        if q_type == "mcq":
            options = [str(opt) for opt in data["options"]]
            return MultipleChoiceQuestion(
                text=text,
                options=options,
                answer=answer,
                category=category,
                difficulty=difficulty,
                explanation=explanation,
            )
        if q_type == "true_false":
            return TrueFalseQuestion(
                text=text,
                answer=answer,
                category=category,
                difficulty=difficulty,
                explanation=explanation,
            )
        if q_type == "short_answer":
            aliases = [str(a) for a in data.get("aliases", [])]
            return ShortAnswerQuestion(
                text=text,
                answer=answer,
                category=category,
                difficulty=difficulty,
                explanation=explanation,
                accepted_aliases=aliases,
            )
        raise ValueError(f"Unsupported question type: {q_type!r}")

    @property
    def total_count(self) -> int:
        return len(self._questions)

    def get_categories(self) -> List[str]:
        """Return sorted unique category names."""
        return sorted({q.category for q in self._questions})

    def filter_questions(
        self,
        category: str = ALL_OPTION,
        difficulty: str = ALL_OPTION,
    ) -> List[Question]:
        """Return questions matching optional category and difficulty filters."""
        result = self._questions
        if category and category != ALL_OPTION:
            result = [q for q in result if q.category.lower() == category.lower()]
        if difficulty and difficulty != ALL_OPTION:
            target = Difficulty.from_string(difficulty)
            result = [q for q in result if q.difficulty == target]
        return list(result)


class LeaderboardManager:
    """Handles persistent storage of top quiz scores in a JSON file."""

    def __init__(self, json_path: Optional[Path] = None, max_entries: int = 10) -> None:
        self._path = Path(json_path) if json_path else Path(__file__).parent / "leaderboard.json"
        self._max_entries = max(1, max_entries)
        self._entries: List[Dict[str, object]] = []
        self.load()

    def load(self) -> None:
        if not self._path.exists():
            self._entries = []
            return
        try:
            with self._path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, list):
                self._entries = data
            else:
                self._entries = []
        except (OSError, json.JSONDecodeError):
            self._entries = []

    def save(self) -> None:
        with self._path.open("w", encoding="utf-8") as file:
            json.dump(self._entries, file, indent=2)

    def add_entry(
        self,
        player_name: str,
        score: int,
        accuracy: float,
        category: str,
        difficulty: str,
        correct: int,
        total: int,
    ) -> Dict[str, object]:
        entry: Dict[str, object] = {
            "name": player_name.strip() or "Player",
            "score": int(score),
            "accuracy": round(float(accuracy), 1),
            "category": category,
            "difficulty": difficulty,
            "correct": int(correct),
            "total": int(total),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        self._entries.append(entry)
        self._entries.sort(
            key=lambda item: (int(item.get("score", 0)), float(item.get("accuracy", 0.0))),
            reverse=True,
        )
        self._entries = self._entries[: self._max_entries]
        self.save()
        return entry

    def get_entries(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._entries]

    def clear(self) -> None:
        self._entries = []
        self.save()
