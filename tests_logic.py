"""Unit tests for the pure Python OOP logic layer (no tkinter required)."""

from pathlib import Path
import tempfile
import unittest

from engine import QuizSession, QuizSettings, QuizState
from models import (
    Difficulty,
    MultipleChoiceQuestion,
    Player,
    Question,
    ShortAnswerQuestion,
    TrueFalseQuestion,
)
from repository import LeaderboardManager, QuestionBank


class TestModels(unittest.TestCase):
    def test_question_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            Question("Text?", "Ans", "General", Difficulty.EASY)  # type: ignore[abstract]

    def test_mcq_check_and_fifty_fifty(self) -> None:
        q = MultipleChoiceQuestion(
            text="2 + 2 = ?",
            options=["1", "2", "3", "4"],
            answer="4",
            category="Math",
            difficulty=Difficulty.EASY,
            shuffle_options=False,
        )
        self.assertTrue(q.check_answer("4"))
        self.assertFalse(q.check_answer("3"))
        removed = q.get_fifty_fifty_removable()
        self.assertEqual(len(removed), 2)
        self.assertNotIn("4", removed)

    def test_true_false_case_insensitive(self) -> None:
        q = TrueFalseQuestion(
            text="Python is dynamically typed.",
            answer="True",
            category="Python",
            difficulty=Difficulty.EASY,
        )
        self.assertTrue(q.check_answer("true"))
        self.assertTrue(q.check_answer("  TRUE "))
        self.assertFalse(q.check_answer("false"))

    def test_short_answer_aliases_and_whitespace(self) -> None:
        q = ShortAnswerQuestion(
            text="Module for ABC?",
            answer="abc",
            category="Python",
            difficulty=Difficulty.MEDIUM,
            accepted_aliases=["abc module"],
        )
        self.assertTrue(q.check_answer("  ABC  "))
        self.assertTrue(q.check_answer("abc   module"))
        self.assertFalse(q.check_answer("xyz"))

    def test_player_stats_and_streaks(self) -> None:
        player = Player("Amina")
        player.record_correct(20)
        player.record_correct(25)
        player.record_wrong()
        player.record_skip()

        self.assertEqual(player.score, 45)
        self.assertEqual(player.best_streak, 2)
        self.assertEqual(player.streak, 0)
        self.assertEqual(player.total_answered, 4)
        self.assertAlmostEqual(player.accuracy, 50.0)


class TestRepositoryAndEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.bank = QuestionBank(Path(__file__).parent / "questions.json")

    def test_question_bank_loads_all_types_and_filters(self) -> None:
        self.assertGreaterEqual(self.bank.total_count, 30)
        categories = self.bank.get_categories()
        self.assertIn("Python & OOP", categories)
        hard_py = self.bank.filter_questions(category="Python & OOP", difficulty="Hard")
        self.assertGreaterEqual(len(hard_py), 1)
        self.assertTrue(all(q.difficulty == Difficulty.HARD for q in hard_py))

    def test_quiz_session_full_flow(self) -> None:
        settings = QuizSettings(
            player_name="Tester",
            category="Python & OOP",
            difficulty="All",
            num_questions=3,
            time_per_question=20,
        )
        session = QuizSession(self.bank, settings)
        self.assertEqual(session.state, QuizState.IDLE)

        first = session.start()
        self.assertEqual(session.state, QuizState.IN_PROGRESS)

        # Correct answer with full time remaining gives speed bonus
        fb1 = session.submit_answer(first.answer, time_remaining=20)
        self.assertTrue(fb1.is_correct)
        self.assertEqual(fb1.speed_bonus, 10)
        self.assertEqual(fb1.current_streak, 1)

        second = session.next_question()
        self.assertIsNotNone(second)
        fb2 = session.submit_answer(second.answer, time_remaining=10)
        self.assertTrue(fb2.is_correct)
        self.assertEqual(fb2.streak_bonus, 5)
        self.assertEqual(fb2.current_streak, 2)

        third = session.next_question()
        self.assertIsNotNone(third)
        fb3 = session.skip_question(timed_out=True)
        self.assertTrue(fb3.is_skipped)
        self.assertEqual(fb3.current_streak, 0)

        self.assertIsNone(session.next_question())
        self.assertEqual(session.state, QuizState.FINISHED)
        summary = session.get_summary()
        self.assertEqual(summary["correct"], 2)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["total"], 3)

    def test_leaderboard_persistence_and_sorting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "lb.json"
            manager = LeaderboardManager(path, max_entries=2)
            manager.add_entry("Low", 20, 50.0, "All", "All", 1, 2)
            manager.add_entry("High", 90, 100.0, "All", "All", 3, 3)
            manager.add_entry("Mid", 50, 75.0, "All", "All", 2, 3)

            reloaded = LeaderboardManager(path, max_entries=2)
            entries = reloaded.get_entries()
            self.assertEqual([e["name"] for e in entries], ["High", "Mid"])

            reloaded.clear()
            self.assertEqual(reloaded.get_entries(), [])


if __name__ == "__main__":
    unittest.main()
