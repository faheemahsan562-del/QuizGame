"""Pure Python quiz game engine (completely decoupled from tkinter).

Manages quiz lifecycle, question selection, timer/streak scoring, lifelines,
answer history, and result summaries.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import random
from typing import Dict, List, Optional

from models import AnswerRecord, Player, Question
from repository import ALL_OPTION, QuestionBank


class QuizState(Enum):
    """Finite state machine states for a QuizSession."""

    IDLE = "idle"
    IN_PROGRESS = "in_progress"
    ANSWERED = "answered"
    FINISHED = "finished"


@dataclass(frozen=True)
class QuizSettings:
    """Configuration supplied when starting a new quiz session."""

    player_name: str = "Player"
    category: str = ALL_OPTION
    difficulty: str = ALL_OPTION
    num_questions: int = 10
    time_per_question: int = 25


@dataclass(frozen=True)
class AnswerFeedback:
    """Value object returned to the UI after answering or skipping a question."""

    is_correct: bool
    is_skipped: bool
    correct_answer: str
    explanation: str
    points_earned: int
    speed_bonus: int
    streak_bonus: int
    current_score: int
    current_streak: int


class QuizSession:
    """Controls the rules and state transitions of a single quiz playthrough."""

    MAX_FIFTY_FIFTY_USES = 2

    def __init__(self, question_bank: QuestionBank, settings: QuizSettings) -> None:
        self._bank = question_bank
        self._settings = settings
        self._player = Player(settings.player_name)
        self._questions: List[Question] = []
        self._current_options: List[str] = []
        self._current_index = -1
        self._history: List[AnswerRecord] = []
        self._state = QuizState.IDLE
        self._fifty_fifty_remaining = self.MAX_FIFTY_FIFTY_USES
        self._fifty_fifty_used_on_current = False

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def player(self) -> Player:
        return self._player

    @property
    def settings(self) -> QuizSettings:
        return self._settings

    @property
    def state(self) -> QuizState:
        return self._state

    @property
    def total_questions(self) -> int:
        return len(self._questions)

    @property
    def current_number(self) -> int:
        """1-based index of the current question."""
        return self._current_index + 1 if self._current_index >= 0 else 0

    @property
    def current_question(self) -> Optional[Question]:
        if 0 <= self._current_index < len(self._questions):
            return self._questions[self._current_index]
        return None

    @property
    def current_options(self) -> List[str]:
        return list(self._current_options)

    @property
    def history(self) -> List[AnswerRecord]:
        return list(self._history)

    @property
    def fifty_fifty_remaining(self) -> int:
        return self._fifty_fifty_remaining

    @property
    def has_next(self) -> bool:
        return self._current_index + 1 < len(self._questions)

    @property
    def progress_text(self) -> str:
        if not self._questions:
            return "0 / 0"
        return f"Question {self.current_number} of {self.total_questions}"

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> Question:
        """Select and shuffle questions, then move to the first question."""
        pool = self._bank.filter_questions(
            category=self._settings.category,
            difficulty=self._settings.difficulty,
        )
        if not pool:
            raise ValueError(
                f"No questions found for category={self._settings.category!r}, "
                f"difficulty={self._settings.difficulty!r}."
            )

        count = min(max(1, self._settings.num_questions), len(pool))
        self._questions = random.sample(pool, count)
        self._player.reset()
        self._history.clear()
        self._fifty_fifty_remaining = self.MAX_FIFTY_FIFTY_USES
        self._current_index = 0
        self._prepare_current_question()
        self._state = QuizState.IN_PROGRESS
        return self._questions[0]

    def _prepare_current_question(self) -> None:
        question = self.current_question
        self._current_options = question.get_options() if question else []
        self._fifty_fifty_used_on_current = False

    def next_question(self) -> Optional[Question]:
        """Advance to the next question, or mark the quiz as FINISHED."""
        if self._state == QuizState.IDLE:
            raise RuntimeError("Quiz has not been started yet.")
        if not self.has_next:
            self._state = QuizState.FINISHED
            return None

        self._current_index += 1
        self._prepare_current_question()
        self._state = QuizState.IN_PROGRESS
        return self.current_question

    # ── Gameplay Actions ──────────────────────────────────────────────────────

    def can_use_fifty_fifty(self) -> bool:
        question = self.current_question
        return (
            self._state == QuizState.IN_PROGRESS
            and question is not None
            and self._fifty_fifty_remaining > 0
            and not self._fifty_fifty_used_on_current
            and len(question.get_fifty_fifty_removable()) > 0
        )

    def use_fifty_fifty(self) -> List[str]:
        """Consume one 50/50 lifeline and return wrong options to disable."""
        if not self.can_use_fifty_fifty():
            return []
        question = self.current_question
        assert question is not None
        removable = question.get_fifty_fifty_removable()
        if removable:
            self._fifty_fifty_remaining -= 1
            self._fifty_fifty_used_on_current = True
        return removable

    def _calculate_points(self, question: Question, time_remaining: float) -> tuple[int, int, int]:
        """Return (total_points, speed_bonus, streak_bonus) for a correct answer."""
        base = question.base_points()
        ratio = 0.0
        if self._settings.time_per_question > 0:
            ratio = max(0.0, min(1.0, time_remaining / self._settings.time_per_question))
        speed_bonus = round(ratio * 10)
        # Streak bonus applies starting from the 2nd consecutive correct answer
        upcoming_streak = self._player.streak + 1
        streak_bonus = min((upcoming_streak - 1) * 5, 20) if upcoming_streak >= 2 else 0
        return base + speed_bonus + streak_bonus, speed_bonus, streak_bonus

    def submit_answer(self, user_answer: str, time_remaining: float = 0.0) -> AnswerFeedback:
        """Evaluate the player's answer, update score/streak, and record history."""
        if self._state != QuizState.IN_PROGRESS or self.current_question is None:
            raise RuntimeError("Cannot submit an answer when no question is active.")

        question = self.current_question
        cleaned_answer = (user_answer or "").strip()
        time_taken = max(0.0, self._settings.time_per_question - max(0.0, time_remaining))

        is_correct = question.check_answer(cleaned_answer)
        if is_correct:
            total_points, speed_bonus, streak_bonus = self._calculate_points(
                question, time_remaining
            )
            self._player.record_correct(total_points)
        else:
            total_points = speed_bonus = streak_bonus = 0
            self._player.record_wrong()

        self._history.append(
            AnswerRecord(
                question=question,
                user_answer=cleaned_answer or "(blank)",
                is_correct=is_correct,
                is_skipped=False,
                points_earned=total_points,
                time_taken=round(time_taken, 1),
            )
        )
        self._state = QuizState.ANSWERED

        return AnswerFeedback(
            is_correct=is_correct,
            is_skipped=False,
            correct_answer=question.answer,
            explanation=question.explanation,
            points_earned=total_points,
            speed_bonus=speed_bonus,
            streak_bonus=streak_bonus,
            current_score=self._player.score,
            current_streak=self._player.streak,
        )

    def skip_question(self, timed_out: bool = False) -> AnswerFeedback:
        """Skip or time out the active question and reset the player's streak."""
        if self._state != QuizState.IN_PROGRESS or self.current_question is None:
            raise RuntimeError("Cannot skip when no question is active.")

        question = self.current_question
        self._player.record_skip()
        time_taken = float(self._settings.time_per_question) if timed_out else 0.0
        label = "(Time Up)" if timed_out else "(Skipped)"

        self._history.append(
            AnswerRecord(
                question=question,
                user_answer=label,
                is_correct=False,
                is_skipped=True,
                points_earned=0,
                time_taken=round(time_taken, 1),
            )
        )
        self._state = QuizState.ANSWERED

        return AnswerFeedback(
            is_correct=False,
            is_skipped=True,
            correct_answer=question.answer,
            explanation=question.explanation,
            points_earned=0,
            speed_bonus=0,
            streak_bonus=0,
            current_score=self._player.score,
            current_streak=self._player.streak,
        )

    # ── Reporting ─────────────────────────────────────────────────────────────

    def calculate_grade(self) -> str:
        accuracy = self._player.accuracy
        if accuracy >= 90:
            return "A+"
        if accuracy >= 80:
            return "A"
        if accuracy >= 70:
            return "B"
        if accuracy >= 60:
            return "C"
        if accuracy >= 50:
            return "D"
        return "F"

    def get_category_breakdown(self) -> Dict[str, Dict[str, int]]:
        breakdown: Dict[str, Dict[str, int]] = {}
        for record in self._history:
            cat = record.question.category
            stats = breakdown.setdefault(cat, {"correct": 0, "total": 0})
            stats["total"] += 1
            if record.is_correct:
                stats["correct"] += 1
        return breakdown

    def get_summary(self) -> Dict[str, object]:
        return {
            "player_name": self._player.name,
            "score": self._player.score,
            "correct": self._player.correct_count,
            "wrong": self._player.wrong_count,
            "skipped": self._player.skipped_count,
            "total": self.total_questions,
            "accuracy": round(self._player.accuracy, 1),
            "best_streak": self._player.best_streak,
            "grade": self.calculate_grade(),
            "category": self._settings.category,
            "difficulty": self._settings.difficulty,
            "category_breakdown": self.get_category_breakdown(),
        }
