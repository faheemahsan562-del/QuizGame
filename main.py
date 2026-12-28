"""Entry point for the Python OOP Quiz Game."""

from pathlib import Path
from tkinter import messagebox
import tkinter as tk

from repository import LeaderboardManager, QuestionBank
from ui import QuizApp


def main() -> None:
    base_dir = Path(__file__).parent
    try:
        question_bank = QuestionBank(base_dir / "questions.json")
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Failed to Load Questions", str(exc))
        root.destroy()
        raise SystemExit(1) from exc

    leaderboard = LeaderboardManager(base_dir / "leaderboard.json")
    app = QuizApp(question_bank=question_bank, leaderboard=leaderboard)
    app.mainloop()


if __name__ == "__main__":
    main()
