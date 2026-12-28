"""Tkinter frontend for the OOP Quiz Game.

This module contains ONLY presentation and user-interaction code.
All quiz rules, scoring, validation, and data persistence live in
models.py, repository.py, and engine.py.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional, Type

from engine import AnswerFeedback, QuizSession, QuizSettings, QuizState
from models import (
    Difficulty,
    MultipleChoiceQuestion,
    ShortAnswerQuestion,
    TrueFalseQuestion,
)
from repository import ALL_OPTION, LeaderboardManager, QuestionBank

# ── Theme Palette ─────────────────────────────────────────────────────────────
COLORS = {
    "bg": "#0F172A",           # Deep slate background
    "surface": "#1E293B",      # Card background
    "surface_alt": "#334155",  # Elevated control / hover background
    "border": "#475569",       # Subtle border
    "text": "#F8FAFC",         # Primary text
    "muted": "#94A3B8",        # Secondary text
    "accent": "#6366F1",       # Indigo primary CTA
    "accent_hover": "#818CF8",
    "success": "#22C55E",      # Emerald correct
    "success_bg": "#14532D",
    "danger": "#EF4444",       # Crimson wrong
    "danger_bg": "#7F1D1D",
    "warning": "#F59E0B",      # Amber timer / streak
    "warning_bg": "#78350F",
    "disabled_bg": "#1E293B",
    "disabled_fg": "#64748B",
}

FONT_FAMILY = "Segoe UI"


def make_button(
    parent: tk.Misc,
    text: str,
    command,
    bg: str = COLORS["accent"],
    fg: str = COLORS["text"],
    hover_bg: Optional[str] = COLORS["accent_hover"],
    font_size: int = 11,
    bold: bool = True,
    pady: int = 10,
    padx: int = 18,
    **kwargs,
) -> tk.Button:
    """Create a consistently styled flat tkinter Button with hover highlight."""
    weight = "bold" if bold else "normal"
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover_bg or bg,
        activeforeground=fg,
        disabledforeground=COLORS["disabled_fg"],
        font=(FONT_FAMILY, font_size, weight),
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=padx,
        pady=pady,
        **kwargs,
    )
    if hover_bg:
        btn.bind(
            "<Enter>",
            lambda _e, b=btn, h=hover_bg: b.config(bg=h) if b["state"] == tk.NORMAL else None,
        )
        btn.bind(
            "<Leave>",
            lambda _e, b=btn, o=bg: b.config(bg=o) if b["state"] == tk.NORMAL else None,
        )
    return btn


class BaseScreen(tk.Frame):
    """Abstract base screen inheriting from tk.Frame."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, bg=COLORS["bg"])
        self.app = app

    def on_show(self, **kwargs) -> None:
        """Hook invoked whenever this screen is brought to the front."""

    def on_hide(self) -> None:
        """Hook invoked before switching away from this screen."""


class WelcomeScreen(BaseScreen):
    """Landing screen where players configure and start a quiz."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, app)
        self._name_var = tk.StringVar(value="Player")
        self._category_var = tk.StringVar(value=ALL_OPTION)
        self._difficulty_var = tk.StringVar(value=ALL_OPTION)
        self._count_var = tk.IntVar(value=10)
        self._timer_var = tk.IntVar(value=25)
        self._available_label_var = tk.StringVar()

        self._build_ui()
        self._category_var.trace_add("write", lambda *_: self._refresh_available_count())
        self._difficulty_var.trace_add("write", lambda *_: self._refresh_available_count())

    def _build_ui(self) -> None:
        wrapper = tk.Frame(self, bg=COLORS["bg"])
        wrapper.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        tk.Label(
            wrapper,
            text="PYTHON OOP QUIZ",
            font=(FONT_FAMILY, 28, "bold"),
            bg=COLORS["bg"],
            fg=COLORS["text"],
        ).pack(pady=(0, 4))

        tk.Label(
            wrapper,
            text="Pure Python OOP Engine  •  Tkinter Frontend",
            font=(FONT_FAMILY, 11),
            bg=COLORS["bg"],
            fg=COLORS["muted"],
        ).pack(pady=(0, 22))

        # Configuration card
        card = tk.Frame(
            wrapper,
            bg=COLORS["surface"],
            padx=34,
            pady=28,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        card.pack(fill="x")

        # Player name
        self._field_label(card, "PLAYER NAME").grid(row=0, column=0, sticky="w", pady=(0, 6))
        name_entry = tk.Entry(
            card,
            textvariable=self._name_var,
            font=(FONT_FAMILY, 12),
            bg=COLORS["bg"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", ipady=7, pady=(0, 16))
        name_entry.bind("<Return>", lambda _e: self._on_start())

        # Category & Difficulty
        categories = [ALL_OPTION, *self.app.question_bank.get_categories()]
        difficulties = [ALL_OPTION, *(d.label for d in Difficulty)]

        self._field_label(card, "CATEGORY").grid(row=2, column=0, sticky="w", padx=(0, 12), pady=(0, 6))
        self._field_label(card, "DIFFICULTY").grid(row=2, column=1, sticky="w", pady=(0, 6))

        cat_combo = ttk.Combobox(
            card,
            textvariable=self._category_var,
            values=categories,
            state="readonly",
            width=22,
            font=(FONT_FAMILY, 10),
        )
        cat_combo.grid(row=3, column=0, sticky="ew", padx=(0, 12), ipady=4, pady=(0, 16))

        diff_combo = ttk.Combobox(
            card,
            textvariable=self._difficulty_var,
            values=difficulties,
            state="readonly",
            width=16,
            font=(FONT_FAMILY, 10),
        )
        diff_combo.grid(row=3, column=1, sticky="ew", ipady=4, pady=(0, 16))

        # Question count & Time per question
        self._field_label(card, "QUESTIONS").grid(row=4, column=0, sticky="w", padx=(0, 12), pady=(0, 6))
        self._field_label(card, "SECONDS / QUESTION").grid(row=4, column=1, sticky="w", pady=(0, 6))

        self._count_spin = ttk.Spinbox(
            card,
            from_=1,
            to=self.app.question_bank.total_count,
            textvariable=self._count_var,
            width=10,
            font=(FONT_FAMILY, 10),
        )
        self._count_spin.grid(row=5, column=0, sticky="ew", padx=(0, 12), ipady=3, pady=(0, 8))

        timer_combo = ttk.Combobox(
            card,
            textvariable=self._timer_var,
            values=[15, 20, 25, 30, 45, 60],
            state="readonly",
            width=10,
            font=(FONT_FAMILY, 10),
        )
        timer_combo.grid(row=5, column=1, sticky="ew", ipady=3, pady=(0, 8))

        tk.Label(
            card,
            textvariable=self._available_label_var,
            font=(FONT_FAMILY, 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, 18))

        # Start CTA
        self._start_btn = make_button(
            card,
            text="Start Quiz",
            command=self._on_start,
            bg=COLORS["accent"],
            hover_bg=COLORS["accent_hover"],
            font_size=12,
            pady=12,
        )
        self._start_btn.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        # Secondary actions
        make_button(
            card,
            text="View Leaderboard",
            command=lambda: self.app.show_screen(LeaderboardScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
            pady=9,
        ).grid(row=8, column=0, columnspan=2, sticky="ew")

        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=1)

    @staticmethod
    def _field_label(parent: tk.Misc, text: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            font=(FONT_FAMILY, 9, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        )

    def on_show(self, **kwargs) -> None:
        self._refresh_available_count()

    def _refresh_available_count(self) -> None:
        matches = self.app.question_bank.filter_questions(
            category=self._category_var.get(),
            difficulty=self._difficulty_var.get(),
        )
        count = len(matches)
        if count == 0:
            self._available_label_var.set("No questions match this filter.")
            self._start_btn.config(state=tk.DISABLED, bg=COLORS["disabled_bg"])
            self._count_spin.config(from_=0, to=0)
            self._count_var.set(0)
        else:
            self._available_label_var.set(f"{count} question(s) available for this selection.")
            self._start_btn.config(state=tk.NORMAL, bg=COLORS["accent"])
            self._count_spin.config(from_=1, to=count)
            current = self._safe_get_count(count)
            self._count_var.set(min(max(1, current), count))

    def _safe_get_count(self, fallback: int) -> int:
        try:
            return int(self._count_var.get())
        except (tk.TclError, ValueError):
            return min(10, fallback)

    def _on_start(self) -> None:
        matches = self.app.question_bank.filter_questions(
            category=self._category_var.get(),
            difficulty=self._difficulty_var.get(),
        )
        if not matches:
            messagebox.showwarning("No Questions", "Please pick a different category or difficulty.")
            return

        num_questions = min(max(1, self._safe_get_count(len(matches))), len(matches))
        try:
            seconds = int(self._timer_var.get())
        except (tk.TclError, ValueError):
            seconds = 25

        settings = QuizSettings(
            player_name=self._name_var.get().strip() or "Player",
            category=self._category_var.get(),
            difficulty=self._difficulty_var.get(),
            num_questions=num_questions,
            time_per_question=max(5, seconds),
        )
        self.app.start_new_quiz(settings)


class QuizScreen(BaseScreen):
    """Active gameplay screen with timer, polymorphic answer UI, and feedback."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, app)
        self._timer_after_id: Optional[str] = None
        self._time_remaining = 0
        self._option_buttons: Dict[str, tk.Button] = {}
        self._ordered_options: List[str] = []
        self._short_entry: Optional[tk.Entry] = None
        self._short_var = tk.StringVar()
        self._submit_btn: Optional[tk.Button] = None

        self._build_ui()

    def _build_ui(self) -> None:
        # Top status bar
        header = tk.Frame(self, bg=COLORS["surface"], padx=24, pady=14)
        header.pack(fill="x")

        left = tk.Frame(header, bg=COLORS["surface"])
        left.pack(side="left")

        self._progress_lbl = tk.Label(
            left,
            text="Question 1 of 10",
            font=(FONT_FAMILY, 12, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        )
        self._progress_lbl.pack(anchor="w")

        self._meta_lbl = tk.Label(
            left,
            text="Category  •  Difficulty",
            font=(FONT_FAMILY, 9),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
        )
        self._meta_lbl.pack(anchor="w")

        right = tk.Frame(header, bg=COLORS["surface"])
        right.pack(side="right")

        self._streak_lbl = tk.Label(
            right,
            text="Streak: 0",
            font=(FONT_FAMILY, 11, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["warning"],
        )
        self._streak_lbl.pack(side="left", padx=(0, 18))

        self._score_lbl = tk.Label(
            right,
            text="Score: 0",
            font=(FONT_FAMILY, 12, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["accent_hover"],
        )
        self._score_lbl.pack(side="left", padx=(0, 16))

        make_button(
            right,
            text="Quit",
            command=self._confirm_quit,
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=9,
            pady=5,
            padx=12,
        ).pack(side="left")

        # Timer strip
        timer_row = tk.Frame(self, bg=COLORS["bg"], padx=24, pady=10)
        timer_row.pack(fill="x")

        self._timer_bar = ttk.Progressbar(
            timer_row,
            orient="horizontal",
            mode="determinate",
            style="Timer.Horizontal.TProgressbar",
        )
        self._timer_bar.pack(side="left", fill="x", expand=True, padx=(0, 14))

        self._timer_lbl = tk.Label(
            timer_row,
            text="25s",
            font=(FONT_FAMILY, 11, "bold"),
            bg=COLORS["bg"],
            fg=COLORS["warning"],
            width=5,
            anchor="e",
        )
        self._timer_lbl.pack(side="right")

        # Main content container
        body = tk.Frame(self, bg=COLORS["bg"], padx=32, pady=8)
        body.pack(fill="both", expand=True)

        # Question card
        q_card = tk.Frame(
            body,
            bg=COLORS["surface"],
            padx=28,
            pady=24,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        q_card.pack(fill="x", pady=(4, 18))

        self._type_badge = tk.Label(
            q_card,
            text="MULTIPLE CHOICE",
            font=(FONT_FAMILY, 8, "bold"),
            bg=COLORS["surface_alt"],
            fg=COLORS["accent_hover"],
            padx=10,
            pady=3,
        )
        self._type_badge.pack(anchor="w", pady=(0, 12))

        self._question_lbl = tk.Label(
            q_card,
            text="",
            font=(FONT_FAMILY, 15, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            wraplength=760,
            justify="left",
            anchor="w",
        )
        self._question_lbl.pack(fill="x")

        # Dynamic answer widgets container
        self._answers_frame = tk.Frame(body, bg=COLORS["bg"])
        self._answers_frame.pack(fill="x", pady=(0, 14))

        # Lifelines / action row
        self._actions_row = tk.Frame(body, bg=COLORS["bg"])
        self._actions_row.pack(fill="x", pady=(0, 12))

        self._hint_btn = make_button(
            self._actions_row,
            text="50/50 Hint (2)",
            command=self._use_fifty_fifty,
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
            pady=7,
            padx=14,
        )
        self._hint_btn.pack(side="left", padx=(0, 10))

        self._skip_btn = make_button(
            self._actions_row,
            text="Skip Question",
            command=self._skip_question,
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
            pady=7,
            padx=14,
        )
        self._skip_btn.pack(side="left")

        # Feedback banner (hidden until answered)
        self._feedback_card = tk.Frame(body, bg=COLORS["surface"], padx=20, pady=14)
        self._feedback_title = tk.Label(
            self._feedback_card,
            text="",
            font=(FONT_FAMILY, 12, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            anchor="w",
        )
        self._feedback_title.pack(fill="x")

        self._feedback_detail = tk.Label(
            self._feedback_card,
            text="",
            font=(FONT_FAMILY, 10),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            wraplength=760,
            justify="left",
            anchor="w",
        )
        self._feedback_detail.pack(fill="x", pady=(4, 0))

        # Next / Finish button
        self._next_btn = make_button(
            body,
            text="Next Question →",
            command=self._advance,
            bg=COLORS["accent"],
            hover_bg=COLORS["accent_hover"],
            font_size=11,
            pady=11,
        )

    def on_show(self, **kwargs) -> None:
        self._bind_shortcuts()
        self._render_current_question()

    def on_hide(self) -> None:
        self._cancel_timer()
        self._unbind_shortcuts()

    def _bind_shortcuts(self) -> None:
        self.app.bind("<Key>", self._handle_keypress)

    def _unbind_shortcuts(self) -> None:
        self.app.unbind("<Key>")

    def _handle_keypress(self, event: tk.Event) -> None:
        session = self.app.session
        if session is None:
            return
        # Don't steal digit keys while typing inside the short-answer entry box
        if isinstance(event.widget, tk.Entry):
            if event.keysym == "Return" and session.state == QuizState.ANSWERED:
                self._advance()
            return

        if session.state == QuizState.ANSWERED and event.keysym in ("Return", "space"):
            self._advance()
            return

        if session.state == QuizState.IN_PROGRESS and event.char in ("1", "2", "3", "4"):
            idx = int(event.char) - 1
            if 0 <= idx < len(self._ordered_options):
                choice = self._ordered_options[idx]
                btn = self._option_buttons.get(choice)
                if btn and btn["state"] == tk.NORMAL:
                    self._submit_answer(choice)

    def _render_current_question(self) -> None:
        session = self.app.session
        if session is None or session.current_question is None:
            return

        question = session.current_question
        self._progress_lbl.config(text=session.progress_text)
        self._meta_lbl.config(text=f"{question.category}  •  {question.difficulty.label} ({question.base_points()} pts)")
        self._score_lbl.config(text=f"Score: {session.player.score}")
        self._streak_lbl.config(text=f"Streak: {session.player.streak}")
        self._question_lbl.config(text=question.text)

        # Hide feedback & next button
        self._feedback_card.pack_forget()
        self._next_btn.pack_forget()

        # Clear previous answer controls
        for widget in self._answers_frame.winfo_children():
            widget.destroy()
        self._option_buttons.clear()
        self._ordered_options = session.current_options
        self._short_entry = None
        self._submit_btn = None

        # Render polymorphic input based on question subclass
        if isinstance(question, MultipleChoiceQuestion):
            self._type_badge.config(text="MULTIPLE CHOICE  (keys 1–4)")
            self._build_mcq_controls(self._ordered_options)
        elif isinstance(question, TrueFalseQuestion):
            self._type_badge.config(text="TRUE / FALSE  (keys 1–2)")
            self._build_tf_controls(self._ordered_options)
        elif isinstance(question, ShortAnswerQuestion):
            self._type_badge.config(text="SHORT ANSWER")
            self._build_short_answer_controls()

        # Update lifeline controls
        self._update_hint_button()
        self._skip_btn.config(state=tk.NORMAL)

        # Start countdown timer
        self._time_remaining = session.settings.time_per_question
        self._timer_bar.config(maximum=session.settings.time_per_question, value=self._time_remaining)
        self._update_timer_label()
        self._schedule_timer_tick()

    def _build_mcq_controls(self, options: List[str]) -> None:
        grid_frame = tk.Frame(self._answers_frame, bg=COLORS["bg"])
        grid_frame.pack(fill="x")
        grid_frame.columnconfigure(0, weight=1, uniform="opt")
        grid_frame.columnconfigure(1, weight=1, uniform="opt")

        for idx, opt in enumerate(options):
            row, col = divmod(idx, 2)
            btn = make_button(
                grid_frame,
                text=f"{idx + 1}.  {opt}",
                command=lambda choice=opt: self._submit_answer(choice),
                bg=COLORS["surface"],
                hover_bg=COLORS["surface_alt"],
                font_size=11,
                bold=False,
                pady=16,
                padx=16,
                anchor="w",
                wraplength=340,
                justify="left",
                highlightthickness=1,
                highlightbackground=COLORS["border"],
            )
            btn.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            self._option_buttons[opt] = btn

    def _build_tf_controls(self, options: List[str]) -> None:
        grid_frame = tk.Frame(self._answers_frame, bg=COLORS["bg"])
        grid_frame.pack(fill="x")
        grid_frame.columnconfigure(0, weight=1, uniform="tf")
        grid_frame.columnconfigure(1, weight=1, uniform="tf")

        for idx, opt in enumerate(options):
            btn = make_button(
                grid_frame,
                text=f"{idx + 1}.  {opt}",
                command=lambda choice=opt: self._submit_answer(choice),
                bg=COLORS["surface"],
                hover_bg=COLORS["surface_alt"],
                font_size=13,
                pady=22,
                highlightthickness=1,
                highlightbackground=COLORS["border"],
            )
            btn.grid(row=0, column=idx, sticky="nsew", padx=8, pady=6)
            self._option_buttons[opt] = btn

    def _build_short_answer_controls(self) -> None:
        self._short_var.set("")
        row = tk.Frame(self._answers_frame, bg=COLORS["bg"])
        row.pack(fill="x", pady=10)

        entry = tk.Entry(
            row,
            textvariable=self._short_var,
            font=(FONT_FAMILY, 13),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        entry.pack(side="left", fill="x", expand=True, ipady=11, padx=(0, 12))
        entry.bind("<Return>", lambda _e: self._submit_short_answer())
        entry.focus_set()
        self._short_entry = entry

        self._submit_btn = make_button(
            row,
            text="Submit Answer",
            command=self._submit_short_answer,
            bg=COLORS["accent"],
            hover_bg=COLORS["accent_hover"],
            font_size=11,
            pady=11,
            padx=22,
        )
        self._submit_btn.pack(side="right")

    def _submit_short_answer(self) -> None:
        session = self.app.session
        if session is None or session.state != QuizState.IN_PROGRESS:
            return
        self._submit_answer(self._short_var.get())

    def _update_hint_button(self) -> None:
        session = self.app.session
        if session is None:
            return
        remaining = session.fifty_fifty_remaining
        self._hint_btn.config(text=f"50/50 Hint ({remaining})")
        if session.can_use_fifty_fifty():
            self._hint_btn.config(state=tk.NORMAL, bg=COLORS["surface_alt"])
        else:
            self._hint_btn.config(state=tk.DISABLED, bg=COLORS["disabled_bg"])

    def _use_fifty_fifty(self) -> None:
        session = self.app.session
        if session is None:
            return
        removable = session.use_fifty_fifty()
        for opt in removable:
            btn = self._option_buttons.get(opt)
            if btn:
                btn.config(state=tk.DISABLED, bg=COLORS["disabled_bg"], text="— eliminated —")
        self._update_hint_button()

    # ── Timer Management ──────────────────────────────────────────────────────

    def _schedule_timer_tick(self) -> None:
        self._cancel_timer()
        self._timer_after_id = self.after(1000, self._on_timer_tick)

    def _cancel_timer(self) -> None:
        if self._timer_after_id is not None:
            try:
                self.after_cancel(self._timer_after_id)
            except tk.TclError:
                pass
            self._timer_after_id = None

    def _on_timer_tick(self) -> None:
        self._timer_after_id = None
        session = self.app.session
        if session is None or session.state != QuizState.IN_PROGRESS:
            return

        self._time_remaining -= 1
        self._timer_bar.config(value=max(0, self._time_remaining))
        self._update_timer_label()

        if self._time_remaining <= 0:
            feedback = session.skip_question(timed_out=True)
            self._show_feedback(feedback, selected_answer=None, timed_out=True)
        else:
            self._schedule_timer_tick()

    def _update_timer_label(self) -> None:
        color = COLORS["danger"] if self._time_remaining <= 5 else COLORS["warning"]
        self._timer_lbl.config(text=f"{max(0, self._time_remaining)}s", fg=color)

    # ── Answer Handling & Feedback ────────────────────────────────────────────

    def _submit_answer(self, choice: str) -> None:
        session = self.app.session
        if session is None or session.state != QuizState.IN_PROGRESS:
            return
        self._cancel_timer()
        feedback = session.submit_answer(choice, time_remaining=float(self._time_remaining))
        self._show_feedback(feedback, selected_answer=choice, timed_out=False)

    def _skip_question(self) -> None:
        session = self.app.session
        if session is None or session.state != QuizState.IN_PROGRESS:
            return
        self._cancel_timer()
        feedback = session.skip_question(timed_out=False)
        self._show_feedback(feedback, selected_answer=None, timed_out=False)

    def _show_feedback(
        self,
        feedback: AnswerFeedback,
        selected_answer: Optional[str],
        timed_out: bool,
    ) -> None:
        # Lock inputs and highlight right/wrong option buttons
        for opt, btn in self._option_buttons.items():
            btn.config(state=tk.DISABLED)
            if opt.lower() == feedback.correct_answer.lower():
                btn.config(bg=COLORS["success_bg"], disabledforeground=COLORS["text"])
            elif selected_answer and opt.lower() == selected_answer.lower() and not feedback.is_correct:
                btn.config(bg=COLORS["danger_bg"], disabledforeground=COLORS["text"])

        if self._short_entry is not None:
            self._short_entry.config(state=tk.DISABLED)
        if self._submit_btn is not None:
            self._submit_btn.config(state=tk.DISABLED)

        self._hint_btn.config(state=tk.DISABLED, bg=COLORS["disabled_bg"])
        self._skip_btn.config(state=tk.DISABLED)

        # Update top metrics
        self._score_lbl.config(text=f"Score: {feedback.current_score}")
        self._streak_lbl.config(text=f"Streak: {feedback.current_streak}")

        # Build feedback banner
        if feedback.is_correct:
            bg = COLORS["success_bg"]
            fg = COLORS["success"]
            bonus_parts = []
            if feedback.speed_bonus > 0:
                bonus_parts.append(f"+{feedback.speed_bonus} speed")
            if feedback.streak_bonus > 0:
                bonus_parts.append(f"+{feedback.streak_bonus} streak")
            bonus_str = f"  ({', '.join(bonus_parts)})" if bonus_parts else ""
            title = f"✓ Correct!  +{feedback.points_earned} pts{bonus_str}"
        elif feedback.is_skipped:
            bg = COLORS["warning_bg"]
            fg = COLORS["warning"]
            title = "⏱ Time's up!" if timed_out else "↷ Question skipped"
        else:
            bg = COLORS["danger_bg"]
            fg = COLORS["danger"]
            title = "✗ Not quite right"

        detail_lines = []
        if not feedback.is_correct:
            detail_lines.append(f"Correct answer: {feedback.correct_answer}")
        if feedback.explanation:
            detail_lines.append(feedback.explanation)

        self._feedback_card.config(bg=bg)
        self._feedback_title.config(text=title, bg=bg, fg=fg)
        self._feedback_detail.config(text="\n".join(detail_lines), bg=bg, fg=COLORS["text"])
        self._feedback_card.pack(fill="x", pady=(4, 14))

        session = self.app.session
        next_text = "Next Question →" if (session and session.has_next) else "View Results →"
        self._next_btn.config(text=next_text)
        self._next_btn.pack(anchor="e")

    def _advance(self) -> None:
        session = self.app.session
        if session is None:
            return
        next_q = session.next_question()
        if next_q is None:
            self.app.finish_current_quiz()
        else:
            self._render_current_question()

    def _confirm_quit(self) -> None:
        if messagebox.askyesno("Quit Quiz", "End the current quiz and return to the main menu?"):
            self.app.show_screen(WelcomeScreen)


class ResultsScreen(BaseScreen):
    """End-of-quiz summary screen with grade, breakdown, and navigation."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, app)
        self._container = tk.Frame(self, bg=COLORS["bg"])
        self._container.place(relx=0.5, rely=0.5, anchor="center")

    def on_show(self, **kwargs) -> None:
        for widget in self._container.winfo_children():
            widget.destroy()

        session = self.app.session
        if session is None:
            return

        summary = session.get_summary()

        tk.Label(
            self._container,
            text="QUIZ COMPLETE",
            font=(FONT_FAMILY, 12, "bold"),
            bg=COLORS["bg"],
            fg=COLORS["accent_hover"],
        ).pack()

        tk.Label(
            self._container,
            text=f"Well done, {summary['player_name']}!",
            font=(FONT_FAMILY, 24, "bold"),
            bg=COLORS["bg"],
            fg=COLORS["text"],
        ).pack(pady=(4, 18))

        card = tk.Frame(
            self._container,
            bg=COLORS["surface"],
            padx=36,
            pady=24,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        card.pack(fill="x")

        # Score + grade header
        top_row = tk.Frame(card, bg=COLORS["surface"])
        top_row.pack(fill="x", pady=(0, 18))

        grade_color = (
            COLORS["success"]
            if summary["accuracy"] >= 70
            else COLORS["warning"]
            if summary["accuracy"] >= 50
            else COLORS["danger"]
        )
        grade_box = tk.Label(
            top_row,
            text=str(summary["grade"]),
            font=(FONT_FAMILY, 30, "bold"),
            bg=COLORS["bg"],
            fg=grade_color,
            width=4,
            pady=8,
        )
        grade_box.pack(side="left", padx=(0, 24))

        stats_right = tk.Frame(top_row, bg=COLORS["surface"])
        stats_right.pack(side="left", fill="x", expand=True)

        tk.Label(
            stats_right,
            text=f"{summary['score']} Points",
            font=(FONT_FAMILY, 22, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            stats_right,
            text=(
                f"Accuracy: {summary['accuracy']}%   •   "
                f"Best Streak: {summary['best_streak']}"
            ),
            font=(FONT_FAMILY, 11),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        # Mini stat pills
        pill_row = tk.Frame(card, bg=COLORS["surface"])
        pill_row.pack(fill="x", pady=(0, 16))
        for label, value, color in (
            ("Correct", summary["correct"], COLORS["success"]),
            ("Wrong", summary["wrong"], COLORS["danger"]),
            ("Skipped", summary["skipped"], COLORS["warning"]),
            ("Total", summary["total"], COLORS["accent_hover"]),
        ):
            pill = tk.Frame(pill_row, bg=COLORS["bg"], padx=18, pady=10)
            pill.pack(side="left", expand=True, fill="x", padx=4)
            tk.Label(pill, text=str(value), font=(FONT_FAMILY, 16, "bold"), bg=COLORS["bg"], fg=color).pack()
            tk.Label(pill, text=label, font=(FONT_FAMILY, 9), bg=COLORS["bg"], fg=COLORS["muted"]).pack()

        # Category breakdown
        breakdown: Dict[str, Dict[str, int]] = summary["category_breakdown"]  # type: ignore[assignment]
        if breakdown:
            tk.Label(
                card,
                text="CATEGORY BREAKDOWN",
                font=(FONT_FAMILY, 9, "bold"),
                bg=COLORS["surface"],
                fg=COLORS["muted"],
                anchor="w",
            ).pack(fill="x", pady=(4, 6))
            for cat, stats in breakdown.items():
                row = tk.Frame(card, bg=COLORS["surface"])
                row.pack(fill="x", pady=2)
                tk.Label(row, text=cat, font=(FONT_FAMILY, 10), bg=COLORS["surface"], fg=COLORS["text"]).pack(
                    side="left"
                )
                tk.Label(
                    row,
                    text=f"{stats['correct']} / {stats['total']}",
                    font=(FONT_FAMILY, 10, "bold"),
                    bg=COLORS["surface"],
                    fg=COLORS["accent_hover"],
                ).pack(side="right")

        # Navigation buttons
        btn_row = tk.Frame(self._container, bg=COLORS["bg"])
        btn_row.pack(fill="x", pady=(20, 0))

        make_button(
            btn_row,
            text="Play Again",
            command=lambda: self.app.start_new_quiz(session.settings),
            bg=COLORS["accent"],
            hover_bg=COLORS["accent_hover"],
            font_size=10,
        ).pack(side="left", expand=True, fill="x", padx=4)

        make_button(
            btn_row,
            text="Review Answers",
            command=lambda: self.app.show_screen(ReviewScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
        ).pack(side="left", expand=True, fill="x", padx=4)

        make_button(
            btn_row,
            text="Leaderboard",
            command=lambda: self.app.show_screen(LeaderboardScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
        ).pack(side="left", expand=True, fill="x", padx=4)

        make_button(
            btn_row,
            text="Main Menu",
            command=lambda: self.app.show_screen(WelcomeScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
        ).pack(side="left", expand=True, fill="x", padx=4)


class ReviewScreen(BaseScreen):
    """Scrollable review of every question and answer from the last quiz."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, app)

        header = tk.Frame(self, bg=COLORS["surface"], padx=24, pady=14)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Answer Review",
            font=(FONT_FAMILY, 16, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(side="left")

        make_button(
            header,
            text="← Back to Results",
            command=lambda: self.app.show_screen(ResultsScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
            pady=7,
            padx=14,
        ).pack(side="right")

        canvas_wrap = tk.Frame(self, bg=COLORS["bg"])
        canvas_wrap.pack(fill="both", expand=True, padx=20, pady=14)

        self._canvas = tk.Canvas(canvas_wrap, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self._canvas.yview)
        self._items_frame = tk.Frame(self._canvas, bg=COLORS["bg"])

        self._items_frame.bind(
            "<Configure>",
            lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._window_id = self._canvas.create_window((0, 0), window=self._items_frame, anchor="nw")
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._window_id, width=e.width),
        )
        self._canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def on_show(self, **kwargs) -> None:
        for widget in self._items_frame.winfo_children():
            widget.destroy()

        session = self.app.session
        if session is None:
            return

        for idx, rec in enumerate(session.history, start=1):
            if rec.is_correct:
                status_text, status_color = f"✓ Correct (+{rec.points_earned} pts)", COLORS["success"]
            elif rec.is_skipped:
                status_text, status_color = "↷ Skipped / Time Up", COLORS["warning"]
            else:
                status_text, status_color = "✗ Wrong", COLORS["danger"]

            card = tk.Frame(
                self._items_frame,
                bg=COLORS["surface"],
                padx=20,
                pady=14,
                highlightthickness=1,
                highlightbackground=COLORS["border"],
            )
            card.pack(fill="x", pady=6)

            top = tk.Frame(card, bg=COLORS["surface"])
            top.pack(fill="x")
            tk.Label(
                top,
                text=f"Q{idx}  •  {rec.question.category} ({rec.question.difficulty.label})",
                font=(FONT_FAMILY, 9, "bold"),
                bg=COLORS["surface"],
                fg=COLORS["muted"],
            ).pack(side="left")
            tk.Label(
                top,
                text=status_text,
                font=(FONT_FAMILY, 9, "bold"),
                bg=COLORS["surface"],
                fg=status_color,
            ).pack(side="right")

            tk.Label(
                card,
                text=rec.question.text,
                font=(FONT_FAMILY, 11, "bold"),
                bg=COLORS["surface"],
                fg=COLORS["text"],
                wraplength=760,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(6, 6))

            tk.Label(
                card,
                text=f"Your answer: {rec.user_answer}",
                font=(FONT_FAMILY, 10),
                bg=COLORS["surface"],
                fg=status_color,
                anchor="w",
            ).pack(fill="x")

            if not rec.is_correct:
                tk.Label(
                    card,
                    text=f"Correct answer: {rec.question.answer}",
                    font=(FONT_FAMILY, 10, "bold"),
                    bg=COLORS["surface"],
                    fg=COLORS["success"],
                    anchor="w",
                ).pack(fill="x", pady=(2, 0))

            if rec.question.explanation:
                tk.Label(
                    card,
                    text=rec.question.explanation,
                    font=(FONT_FAMILY, 9),
                    bg=COLORS["surface"],
                    fg=COLORS["muted"],
                    wraplength=760,
                    justify="left",
                    anchor="w",
                ).pack(fill="x", pady=(4, 0))

        self._canvas.yview_moveto(0)
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def on_hide(self) -> None:
        self._canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event: tk.Event) -> None:
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class LeaderboardScreen(BaseScreen):
    """Persistent top-scores table backed by LeaderboardManager."""

    def __init__(self, parent: tk.Misc, app: "QuizApp") -> None:
        super().__init__(parent, app)

        header = tk.Frame(self, bg=COLORS["surface"], padx=24, pady=14)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Leaderboard (Top 10)",
            font=(FONT_FAMILY, 16, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["text"],
        ).pack(side="left")

        btn_group = tk.Frame(header, bg=COLORS["surface"])
        btn_group.pack(side="right")

        make_button(
            btn_group,
            text="Clear",
            command=self._clear_scores,
            bg=COLORS["danger_bg"],
            hover_bg=COLORS["danger"],
            font_size=10,
            pady=7,
            padx=14,
        ).pack(side="left", padx=(0, 8))

        make_button(
            btn_group,
            text="← Main Menu",
            command=lambda: self.app.show_screen(WelcomeScreen),
            bg=COLORS["surface_alt"],
            hover_bg=COLORS["border"],
            font_size=10,
            pady=7,
            padx=14,
        ).pack(side="left")

        table_wrap = tk.Frame(self, bg=COLORS["bg"], padx=24, pady=24)
        table_wrap.pack(fill="both", expand=True)

        columns = ("rank", "name", "score", "accuracy", "category", "difficulty", "date")
        self._tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            style="Dark.Treeview",
        )
        headings = [
            ("rank", "#", 48, "center"),
            ("name", "Player", 150, "w"),
            ("score", "Score", 80, "center"),
            ("accuracy", "Accuracy", 90, "center"),
            ("category", "Category", 150, "w"),
            ("difficulty", "Difficulty", 90, "center"),
            ("date", "Date", 130, "center"),
        ]
        for col, text, width, anchor in headings:
            self._tree.heading(col, text=text)
            self._tree.column(col, width=width, anchor=anchor)

        self._tree.pack(fill="both", expand=True)

        self._empty_lbl = tk.Label(
            table_wrap,
            text="No scores saved yet. Complete a quiz to appear here!",
            font=(FONT_FAMILY, 11),
            bg=COLORS["bg"],
            fg=COLORS["muted"],
        )

    def on_show(self, **kwargs) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)

        entries = self.app.leaderboard.get_entries()
        if not entries:
            self._empty_lbl.pack(pady=16)
            return

        self._empty_lbl.pack_forget()
        for rank, entry in enumerate(entries, start=1):
            self._tree.insert(
                "",
                "end",
                values=(
                    rank,
                    entry.get("name", "Player"),
                    entry.get("score", 0),
                    f"{entry.get('accuracy', 0.0)}%",
                    entry.get("category", ALL_OPTION),
                    entry.get("difficulty", ALL_OPTION),
                    entry.get("date", ""),
                ),
            )

    def _clear_scores(self) -> None:
        if messagebox.askyesno("Clear Leaderboard", "Delete all saved leaderboard scores?"):
            self.app.leaderboard.clear()
            self.on_show()


class QuizApp(tk.Tk):
    """Main Tkinter application window coordinating screens and logic objects."""

    def __init__(self, question_bank: QuestionBank, leaderboard: LeaderboardManager) -> None:
        super().__init__()
        self.question_bank = question_bank
        self.leaderboard = leaderboard
        self.session: Optional[QuizSession] = None

        self.title("Python OOP Quiz Game")
        self.geometry("880x640")
        self.minsize(780, 560)
        self.configure(bg=COLORS["bg"])

        self._configure_ttk_styles()

        self._container = tk.Frame(self, bg=COLORS["bg"])
        self._container.pack(fill="both", expand=True)
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self._screens: Dict[Type[BaseScreen], BaseScreen] = {}
        self._active_screen: Optional[BaseScreen] = None

        for screen_cls in (
            WelcomeScreen,
            QuizScreen,
            ResultsScreen,
            ReviewScreen,
            LeaderboardScreen,
        ):
            screen = screen_cls(self._container, self)
            screen.grid(row=0, column=0, sticky="nsew")
            self._screens[screen_cls] = screen

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_screen(WelcomeScreen)

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Timer.Horizontal.TProgressbar",
            troughcolor=COLORS["surface"],
            background=COLORS["accent"],
            bordercolor=COLORS["surface"],
            lightcolor=COLORS["accent"],
            darkcolor=COLORS["accent"],
            thickness=10,
        )
        style.configure(
            "Dark.Treeview",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["surface"],
            rowheight=32,
            borderwidth=0,
            font=(FONT_FAMILY, 10),
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=COLORS["surface_alt"],
            foreground=COLORS["text"],
            font=(FONT_FAMILY, 10, "bold"),
            relief="flat",
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", COLORS["accent"])],
            foreground=[("selected", COLORS["text"])],
        )

    def show_screen(self, screen_cls: Type[BaseScreen], **kwargs) -> None:
        if self._active_screen is not None:
            self._active_screen.on_hide()
        next_screen = self._screens[screen_cls]
        next_screen.tkraise()
        self._active_screen = next_screen
        next_screen.on_show(**kwargs)

    def start_new_quiz(self, settings: QuizSettings) -> None:
        session = QuizSession(self.question_bank, settings)
        session.start()
        self.session = session
        self.show_screen(QuizScreen)

    def finish_current_quiz(self) -> None:
        if self.session is not None:
            summary = self.session.get_summary()
            self.leaderboard.add_entry(
                player_name=str(summary["player_name"]),
                score=int(summary["score"]),
                accuracy=float(summary["accuracy"]),
                category=str(summary["category"]),
                difficulty=str(summary["difficulty"]),
                correct=int(summary["correct"]),
                total=int(summary["total"]),
            )
        self.show_screen(ResultsScreen)

    def _on_close(self) -> None:
        if self._active_screen is not None:
            self._active_screen.on_hide()
        self.destroy()
