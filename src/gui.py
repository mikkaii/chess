import tkinter as tk
from tkinter import ttk, messagebox
import chess

from engine import ShannonChessEngine
from tutor import ChessTutor

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
}


class ChessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Shannon Chess — Play vs AI & Interactive Tutor")
        self.root.resizable(False, False)

        self.board = chess.Board()
        self.engine = ShannonChessEngine(max_depth=2)
        self.tutor = ChessTutor(self.engine)

        self.square_size = 68
        self.selected_square = None
        self.legal_targets = set()
        self.last_move = None
        self.hint_move = None
        self.ai_thinking = False

        self.mode_var = tk.StringVar(value="tutor")
        self.depth_var = tk.IntVar(value=2)
        self.status_var = tk.StringVar(value="Your turn (White). Click a piece to move.")

        self._build_ui()
        self._draw_board()
        self._update_eval_bar(0)
        if self.mode_var.get() == "tutor":
            self._show_tutor_opening_tip()

    def _build_ui(self):
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill=tk.BOTH, expand=True)

        # Left: Evaluation Bar + Chessboard Canvas
        left_frame = ttk.Frame(container)
        left_frame.grid(row=0, column=0, padx=(0, 14), sticky="n")

        board_row = ttk.Frame(left_frame)
        board_row.pack()

        self.eval_canvas = tk.Canvas(
            board_row,
            width=22,
            height=8 * self.square_size,
            bg="#1e293b",
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.eval_canvas.pack(side=tk.LEFT, padx=(0, 8))

        self.canvas = tk.Canvas(
            board_row,
            width=8 * self.square_size,
            height=8 * self.square_size,
            highlightthickness=1,
            highlightbackground="#334155",
        )
        self.canvas.pack(side=tk.LEFT)
        self.canvas.bind("<Button-1>", self._on_square_click)

        # Right: Mode Controls, Heuristic Breakdown & Tutor Log
        right_frame = ttk.Frame(container)
        right_frame.grid(row=0, column=1, sticky="nsew")

        # Mode Selector
        mode_box = ttk.LabelFrame(right_frame, text="Game Mode", padding=8)
        mode_box.pack(fill=tk.X, pady=(0, 8))

        ttk.Radiobutton(
            mode_box,
            text="AI Tutor Mode (Live Move Grading & Hints)",
            variable=self.mode_var,
            value="tutor",
            command=self._on_mode_change,
        ).pack(anchor="w")
        ttk.Radiobutton(
            mode_box,
            text="Play vs AI (Standard Match)",
            variable=self.mode_var,
            value="play",
            command=self._on_mode_change,
        ).pack(anchor="w", pady=(2, 0))

        # Difficulty & Action Buttons
        ctrl_box = ttk.LabelFrame(right_frame, text="Controls", padding=8)
        ctrl_box.pack(fill=tk.X, pady=(0, 8))

        depth_row = ttk.Frame(ctrl_box)
        depth_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(depth_row, text="AI Search Depth:").pack(side=tk.LEFT)
        for d, label in [(1, "1 (Fast)"), (2, "2 (Club)"), (3, "3 (Strong)")]:
            ttk.Radiobutton(
                depth_row, text=label, variable=self.depth_var, value=d
            ).pack(side=tk.LEFT, padx=(8, 0))

        btn_row = ttk.Frame(ctrl_box)
        btn_row.pack(fill=tk.X)
        ttk.Button(btn_row, text="Hint (Best Move)", command=self._request_hint).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3)
        )
        ttk.Button(btn_row, text="Undo Turn", command=self._undo_turn).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=3
        )
        ttk.Button(btn_row, text="New Game", command=self._reset_game).pack(
            side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0)
        )

        # Shannon Heuristic Breakdown
        heur_box = ttk.LabelFrame(right_frame, text="Shannon Evaluation Breakdown (White)", padding=8)
        heur_box.pack(fill=tk.X, pady=(0, 8))
        self.heur_label = ttk.Label(
            heur_box,
            text="Material: +0.00 | Position: +0.00 | Center: +0.00 | King: +0.00",
            font=("Consolas", 9),
        )
        self.heur_label.pack(anchor="w")

        # Coach / Move History Log
        ttk.Label(right_frame, text="AI Tutor & Move Log:", font=("Segoe UI", 9, "bold")).pack(
            anchor="w"
        )
        self.log_text = tk.Text(
            right_frame,
            width=52,
            height=18,
            font=("Consolas", 9),
            bg="#0f172a",
            fg="#e2e8f0",
            wrap=tk.WORD,
            padx=8,
            pady=8,
            state=tk.DISABLED,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(4, 6))

        ttk.Label(
            right_frame, textvariable=self.status_var, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

    def _append_log(self, text):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text + "\n\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _update_eval_bar(self, white_cp):
        self.eval_canvas.delete("all")
        h = 8 * self.square_size
        # Clamp centipawn evaluation to [-800, +800] for visual bar ratio
        clamped = max(-800, min(800, white_cp))
        white_ratio = 0.5 + (clamped / 1600.0)
        split_y = int(h * (1.0 - white_ratio))

        self.eval_canvas.create_rectangle(0, 0, 22, split_y, fill="#1e293b", outline="")
        self.eval_canvas.create_rectangle(0, split_y, 22, h, fill="#f8fafc", outline="")
        self.eval_canvas.create_line(0, h // 2, 22, h // 2, fill="#ef4444", width=1)

        breakdown = self.engine.evaluate_breakdown(self.board)
        self.heur_label.config(
            text=(
                f"Mat: {breakdown['material']/100:+.2f} | "
                f"Pos: {breakdown['positioning']/100:+.2f} | "
                f"Ctr: {breakdown['center_control']/100:+.2f} | "
                f"King: {breakdown['king_safety']/100:+.2f}"
            )
        )

    def _draw_board(self):
        self.canvas.delete("all")
        sq_sz = self.square_size

        for rank in range(8):
            for file in range(8):
                sq = chess.square(file, 7 - rank)
                x0 = file * sq_sz
                y0 = rank * sq_sz
                x1 = x0 + sq_sz
                y1 = y0 + sq_sz

                is_light = (rank + file) % 2 == 0
                color = "#e2e8f0" if is_light else "#64748b"

                if self.last_move and sq in (self.last_move.from_square, self.last_move.to_square):
                    color = "#fde68a" if is_light else "#d97706"
                if self.hint_move:
                    if sq == self.hint_move.from_square:
                        color = "#93c5fd"
                    elif sq == self.hint_move.to_square:
                        color = "#86efac"
                if self.selected_square == sq:
                    color = "#38bdf8"

                self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

                # Rank & file labels
                if file == 0:
                    self.canvas.create_text(
                        x0 + 8, y0 + 10, text=str(8 - rank), font=("Segoe UI", 8, "bold"), fill="#1e293b"
                    )
                if rank == 7:
                    self.canvas.create_text(
                        x1 - 8, y1 - 9, text=chr(ord("a") + file), font=("Segoe UI", 8, "bold"), fill="#1e293b"
                    )

                # Legal move indicator dot
                if sq in self.legal_targets:
                    cx, cy = x0 + sq_sz // 2, y0 + sq_sz // 2
                    self.canvas.create_oval(
                        cx - 9, cy - 9, cx + 9, cy + 9, fill="#0284c7", outline=""
                    )

                # Piece glyph
                piece = self.board.piece_at(sq)
                if piece:
                    glyph = UNICODE_PIECES[piece.symbol()]
                    fg = "#0f172a" if piece.color == chess.WHITE else "#020617"
                    self.canvas.create_text(
                        x0 + sq_sz // 2,
                        y0 + sq_sz // 2,
                        text=glyph,
                        font=("Segoe UI Symbol", 36),
                        fill=fg,
                    )

    def _on_mode_change(self):
        if self.mode_var.get() == "tutor":
            self._append_log("[Tutor Mode Enabled] I will evaluate each move you play and suggest improvements.")
            if not self.board.is_game_over() and self.board.turn == chess.WHITE:
                self._request_hint()
        else:
            self.hint_move = None
            self._draw_board()
            self._append_log("[Play vs AI Mode] Standard match — click 'Hint' anytime if you get stuck.")

    def _show_tutor_opening_tip(self):
        self._append_log(
            "Welcome to Tutor Mode! As White, aim to control the center (e4 or d4), "
            "develop your Knights and Bishops early, and castle your King to safety."
        )

    def _request_hint(self):
        if self.board.is_game_over() or self.ai_thinking:
            return
        best_move, explanation, _ = self.tutor.suggest_next_move(
            self.board, depth=self.depth_var.get()
        )
        if best_move:
            self.hint_move = best_move
            self._draw_board()
            self._append_log(f"[Tutor Hint]\n{explanation}")

    def _on_square_click(self, event):
        if self.ai_thinking or self.board.is_game_over() or self.board.turn != chess.WHITE:
            return

        file = event.x // self.square_size
        rank = 7 - (event.y // self.square_size)
        if not (0 <= file <= 7 and 0 <= rank <= 7):
            return

        clicked_sq = chess.square(file, rank)

        # If a piece is already selected and user clicks a legal target square
        if self.selected_square is not None and clicked_sq in self.legal_targets:
            move = chess.Move(self.selected_square, clicked_sq)
            # Auto-promote pawns to Queen for smooth GUI flow
            piece = self.board.piece_at(self.selected_square)
            if piece and piece.piece_type == chess.PAWN and chess.square_rank(clicked_sq) == 7:
                move = chess.Move(self.selected_square, clicked_sq, promotion=chess.QUEEN)

            self._execute_player_move(move)
            return

        # Otherwise select a White piece
        piece = self.board.piece_at(clicked_sq)
        if piece and piece.color == chess.WHITE:
            self.selected_square = clicked_sq
            self.legal_targets = {
                m.to_square for m in self.board.legal_moves if m.from_square == clicked_sq
            }
        else:
            self.selected_square = None
            self.legal_targets = set()

        self._draw_board()

    def _execute_player_move(self, move):
        depth = self.depth_var.get()
        if self.mode_var.get() == "tutor":
            review = self.tutor.review_player_move(self.board, move, depth=depth)
            self._append_log(review["feedback"])
        else:
            self._append_log(f"White played: {self.board.san(move)}")

        self.board.push(move)
        self.last_move = move
        self.selected_square = None
        self.legal_targets = set()
        self.hint_move = None
        self._draw_board()
        self._update_eval_bar(self.engine.evaluate_white(self.board))

        if self._check_game_over():
            return

        self.ai_thinking = True
        self.status_var.set("AI (Black) is thinking...")
        self.root.after(120, self._execute_ai_move)

    def _execute_ai_move(self):
        depth = self.depth_var.get()
        ai_move, white_score, _ = self.engine.choose_best_move(self.board, depth=depth)
        if ai_move:
            san = self.board.san(ai_move)
            self.board.push(ai_move)
            self.last_move = ai_move
            self._append_log(
                f"AI (Black) played: {san}  (Searched {self.engine.nodes_searched} nodes | Eval: {white_score / 100.0:+.2f})"
            )

        self.ai_thinking = False
        self._draw_board()
        self._update_eval_bar(self.engine.evaluate_white(self.board))

        if self._check_game_over():
            return

        self.status_var.set("Your turn (White).")
        if self.mode_var.get() == "tutor":
            best_move, explanation, _ = self.tutor.suggest_next_move(self.board, depth=depth)
            if best_move:
                self.hint_move = best_move
                self._draw_board()
                self._append_log(f"[Next Step Coaching]\n{explanation}")

    def _check_game_over(self):
        if self.board.is_game_over():
            outcome = self.board.outcome()
            if outcome and outcome.winner == chess.WHITE:
                msg = "Checkmate! White wins."
            elif outcome and outcome.winner == chess.BLACK:
                msg = "Checkmate! Black (AI) wins."
            else:
                msg = "Game drawn (Stalemate / Insufficient Material)."
            self.status_var.set(msg)
            self._append_log(f"=== GAME OVER: {msg} ===")
            messagebox.showinfo("Game Over", msg)
            return True
        return False

    def _undo_turn(self):
        if self.ai_thinking or len(self.board.move_stack) < 2:
            return
        self.board.pop()
        self.board.pop()
        self.last_move = self.board.peek() if self.board.move_stack else None
        self.selected_square = None
        self.legal_targets = set()
        self.hint_move = None
        self._draw_board()
        self._update_eval_bar(self.engine.evaluate_white(self.board))
        self.status_var.set("Undid last turn. Your turn (White).")
        self._append_log("Rewound last full turn.")

    def _reset_game(self):
        if self.ai_thinking:
            return
        self.board.reset()
        self.last_move = None
        self.selected_square = None
        self.legal_targets = set()
        self.hint_move = None
        self._clear_log()
        self._draw_board()
        self._update_eval_bar(0)
        self.status_var.set("New game started. Your turn (White).")
        if self.mode_var.get() == "tutor":
            self._show_tutor_opening_tip()


def launch_gui():
    root = tk.Tk()
    ChessApp(root)
    root.mainloop()