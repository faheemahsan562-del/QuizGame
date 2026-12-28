"""Pure Python OOP domain models for the Quiz Game.

Demonstrates:
- Abstraction: Question (ABC) with abstract methods
- Inheritance: MultipleChoiceQuestion, TrueFalseQuestion, ShortAnswerQuestion
- Polymorphism: Uniform interface for displaying options & checking answers
- Encapsulation: Private attributes exposed via @property getters
- Composition: QuizSession composes Player, Question, and AnswerRecord objects
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
import random
from typing import List, Optional, Tuple


class Difficulty(Enum):
    """Supported question difficulty levels with base points and time limits."""

    EASY = ("Easy", 10, 20)
    MEDIUM = ("Medium", 20, 25)
    HARD = ("Hard", 30, 30)

    def __init__(self, label: str, base_points: int, default_seconds: int) -> None:
        self._label = label
        self._base_points = base_points
        self._default_seconds = default_seconds

    @property
    def label(self) -> str:
        return self._label

    @property
    def base_points(self) -> int:
        return self._base_points

    @property
    def default_seconds(self) -> int:
        return self._default_seconds

    @classmethod
    def from_string(cls, value: str) -> "Difficulty":
        normalized = value.strip().upper()
        for member in cls:
            if member.name == normalized or member.label.upper() == normalized:
                return member
        raise ValueError(f"Unknown difficulty: {value!r}")


class Question(ABC):
    """Abstract base class representing a single quiz question."""

    def __init__(
        self,
        text: str,
        answer: str,
        category: str,
        difficulty: Difficulty,
        explanation: str = "",
    ) -> None:
        if not text or not text.strip():
            raise ValueError("Question text cannot be empty.")
        if not answer or not answer.strip():
            raise ValueError("Correct answer cannot be empty.")

        self._text = text.strip()
        self._answer = answer.strip()
        self._category = category.strip() or "General"
        self._difficulty = difficulty
        self._explanation = explanation.strip()

    @property
    def text(self) -> str:
        return self._text

    @property
    def answer(self) -> str:
        return self._answer

    @property
    def category(self) -> str:
        return self._category

    @property
    def difficulty(self) -> Difficulty:
        return self._difficulty

    @property
    def explanation(self) -> str:
        return self._explanation

    @property
    @abstractmethod
    def question_type(self) -> str:
        """Human-readable question type identifier."""

    @abstractmethod
    def get_options(self) -> List[str]:
        """Return selectable choices (empty list for free-text questions)."""

    @abstractmethod
    def check_answer(self, user_answer: str) -> bool:
        """Return True if the provided answer is correct."""

    def base_points(self) -> int:
        """Base point value derived from difficulty."""
        return self._difficulty.base_points

    def get_fifty_fifty_removable(self) -> List[str]:
        """Return up to two incorrect options to eliminate, if supported."""
        return []

    def to_dict(self) -> dict:
        return {
            "type": self.question_type,
            "question": self._text,
            "answer": self._answer,
            "category": self._category,
            "difficulty": self._difficulty.label,
            "explanation": self._explanation,
        }

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(category={self._category!r}, "
            f"difficulty={self._difficulty.label!r}, text={self._text[:35]!r})"
        )


class MultipleChoiceQuestion(Question):
    """Question with multiple selectable options and one correct answer."""

    def __init__(
        self,
        text: str,
        options: List[str],
        answer: str,
        category: str,
        difficulty: Difficulty,
        explanation: str = "",
        shuffle_options: bool = True,
    ) -> None:
        super().__init__(text, answer, category, difficulty, explanation)
        cleaned = [opt.strip() for opt in options if opt and opt.strip()]
        if len(cleaned) < 2:
            raise ValueError("MultipleChoiceQuestion requires at least 2 options.")
        if self._answer not in cleaned:
            raise ValueError(
                f"Answer {self._answer!r} must be present in options {cleaned!r}."
            )
        self._options = cleaned
        self._shuffle_options = shuffle_options

    @property
    def question_type(self) -> str:
        return "mcq"

    def get_options(self) -> List[str]:
        choices = list(self._options)
        if self._shuffle_options:
            random.shuffle(choices)
        return choices

    def check_answer(self, user_answer: str) -> bool:
        if user_answer is None:
            return False
        return user_answer.strip().lower() == self._answer.lower()

    def get_fifty_fifty_removable(self) -> List[str]:
        wrong_options = [opt for opt in self._options if opt.lower() != self._answer.lower()]
        remove_count = min(2, max(0, len(self._options) - 2))
        return random.sample(wrong_options, remove_count)

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["options"] = list(self._options)
        return data


class TrueFalseQuestion(Question):
    """Binary question whose valid answers are 'True' or 'False'."""

    _VALID = ("True", "False")

    def __init__(
        self,
        text: str,
        answer: str,
        category: str,
        difficulty: Difficulty,
        explanation: str = "",
    ) -> None:
        normalized = str(answer).strip().capitalize()
        if normalized not in self._VALID:
            raise ValueError("TrueFalseQuestion answer must be 'True' or 'False'.")
        super().__init__(text, normalized, category, difficulty, explanation)

    @property
    def question_type(self) -> str:
        return "true_false"

    def get_options(self) -> List[str]:
        return list(self._VALID)

    def check_answer(self, user_answer: str) -> bool:
        if user_answer is None:
            return False
        return str(user_answer).strip().capitalize() == self._answer


class ShortAnswerQuestion(Question):
    """Free-text question supporting case-insensitive matching and aliases."""

    def __init__(
        self,
        text: str,
        answer: str,
        category: str,
        difficulty: Difficulty,
        explanation: str = "",
        accepted_aliases: Optional[List[str]] = None,
    ) -> None:
        super().__init__(text, answer, category, difficulty, explanation)
        aliases = accepted_aliases or []
        self._accepted_normalized: Tuple[str, ...] = tuple(
            dict.fromkeys(
                self._normalize(val)
                for val in [self._answer, *aliases]
                if val and str(val).strip()
            )
        )

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(str(value).strip().lower().split())

    @property
    def question_type(self) -> str:
        return "short_answer"

    def get_options(self) -> List[str]:
        return []

    def check_answer(self, user_answer: str) -> bool:
        if user_answer is None:
            return False
        return self._normalize(user_answer) in self._accepted_normalized

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["aliases"] = list(self._accepted_normalized)
        return data


@dataclass(frozen=True)
class AnswerRecord:
    """Immutable record of a player's response to a single question."""

    question: Question
    user_answer: str
    is_correct: bool
    is_skipped: bool
    points_earned: int
    time_taken: float


class Player:
    """Tracks player identity, score, accuracy, and streaks."""

    def __init__(self, name: str = "Player") -> None:
        cleaned = name.strip()
        self._name = cleaned if cleaned else "Player"
        self._score = 0
        self._correct_count = 0
        self._wrong_count = 0
        self._skipped_count = 0
        self._streak = 0
        self._best_streak = 0

    @property
    def name(self) -> str:
        return self._name

    @property
    def score(self) -> int:
        return self._score

    @property
    def correct_count(self) -> int:
        return self._correct_count

    @property
    def wrong_count(self) -> int:
        return self._wrong_count

    @property
    def skipped_count(self) -> int:
        return self._skipped_count

    @property
    def total_answered(self) -> int:
        return self._correct_count + self._wrong_count + self._skipped_count

    @property
    def streak(self) -> int:
        return self._streak

    @property
    def best_streak(self) -> int:
        return self._best_streak

    @property
    def accuracy(self) -> float:
        if self.total_answered == 0:
            return 0.0
        return (self._correct_count / self.total_answered) * 100.0

    def record_correct(self, points: int) -> None:
        self._correct_count += 1
        self._streak += 1
        if self._streak > self._best_streak:
            self._best_streak = self._streak
        self._score += max(0, points)

    def record_wrong(self) -> None:
        self._wrong_count += 1
        self._streak = 0

    def record_skip(self) -> None:
        self._skipped_count += 1
        self._streak = 0

    def reset(self) -> None:
        self._score = 0
        self._correct_count = 0
        self._wrong_count = 0
        self._skipped_count = 0
        self._streak = 0
        self._best_streak = 0
