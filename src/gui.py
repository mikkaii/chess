import tkinter as tk
from tkinter import messagebox
import chess

from engine import ShannonChessEngine
from tutor import ChessTutor

# Solid filled Unicode pieces with custom colors & shadows for crisp contrast
PIECE_GLYPHS = {
    chess.PAWN: "♟",
    chess.KNIGHT: "♞",
    chess.BISHOP: "♝",
    chess.ROOK: "♜",
    chess.QUEEN: "♛",
    chess.KING: "♚",
}

# Color Palette (Modern Slate & Warm Walnut Board)
BG_MAIN = "#0F172A"       # Deep slate background
BG_CARD = "#1E293B"       # Card surface
BG_CARD_ALT = "#263349"   # Subtle elevated border/button
TEXT_PRIMARY = "#F8FAFC"  # Crisp off-white text
TEXT_MUTED = "#94A3B8"    # Soft gray secondary text
ACCENT_BLUE = "#38BDF8"   # Interactive highlight
ACCENT_GREEN = "#22C55E"  # Positive / Hint
ACCENT_AMBER = "#F59E0B"  # Warning / Last move
ACCENT_RED = "#EF4444"    # Blunder / Danger

SQ_LIGHT = "#F0D9B5"      # Warm cream square
SQ_DARK = "#B58863"       # Warm walnut square
SQ_LAST_LIGHT = "#F6F669" # Soft yellow highlight (light)
SQ_LAST_DARK = "#BACA2B"  # Olive gold highlight (dark)
SQ_HINT_FROM = "#7DD3FC"  # Sky blue hint origin
SQ_HINT_TO = "#86EFAC"    # Soft green hint destination
SQ_SELECTED = "#38BDF8"   # Selected piece square


class ChessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Shannon Chess — Play & Learn")
        self.root.configure(bg=BG_MAIN)
        self.root.resizable(False, False)

        self.board = chess.Board()
        self.engine = ShannonChessEngine(max_depth=2)
        self.tutor = ChessTutor(self.engine)

        self.square_size = 72
        self.selected_square = None
        self.legal_targets = set()
        self.last_move = None
        self.hint_move = None
        self.ai_thinking = False

        self.mode_var = tk.StringVar(value="tutor")
        self.depth_var = tk.IntVar(value=2)
        self.status_var = tk.StringVar(value="Your turn — click any white piece to see where it can move.")

        self._build_ui()
        self._draw_board()
        self._update_eval_bar(0)
        if self.mode_var.get() == "tutor":
            self._show_tutor_opening_tip()

    def _make_card(self, parent, title=None):
        frame = tk.Frame(parent, bg=BG_CARD, padx=12, pady=10, highlightbackground="#334155", highlightthickness=1)
        if title:
            lbl = tk.Label(
                frame,
                text=title.upper(),
                bg=BG_CARD,
                fg=TEXT_MUTED,
                font=("Segoe UI", 8, "bold"),
            )
            lbl.pack(anchor="w", pady=(0, 6))
        return frame

    def _make_button(self, parent, text, command, bg=BG_CARD_ALT, fg=TEXT_PRIMARY):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground="#334155",
            activeforeground=TEXT_PRIMARY,
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=6,
            cursor="hand2",
            bd=0,
        )
        return btn

    def _build_ui(self):
        container = tk.Frame(self.root, bg=BG_MAIN, padx=18, pady=18)
        container.pack(fill=tk.BOTH, expand=True)

        # Left Side: Advantage Meter + Chessboard
        left_col = tk.Frame(container, bg=BG_MAIN)
        left_col.grid(row=0, column=0, padx=(0, 18), sticky="n")

        board_wrapper = tk.Frame(left_col, bg=BG_MAIN)
        board_wrapper.pack()

        # Vertical Advantage Bar
        meter_col = tk.Frame(board_wrapper, bg=BG_MAIN)
        meter_col.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(meter_col, text="AI", bg=BG_MAIN, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(pady=(0, 3))
        self.eval_canvas = tk.Canvas(
            meter_col,
            width=18,
            height=8 * self.square_size - 34,
            bg="#1E293B",
            highlightthickness=1,
            highlightbackground="#475569",
        )
        self.eval_canvas.pack()
        tk.Label(meter_col, text="YOU", bg=BG_MAIN, fg=TEXT_PRIMARY, font=("Segoe UI", 8, "bold")).pack(pady=(3, 0))

        # Chessboard Canvas with crisp border
        board_border = tk.Frame(board_wrapper, bg="#334155", padx=3, pady=3)
        board_border.pack(side=tk.LEFT)

        self.canvas = tk.Canvas(
            board_border,
            width=8 * self.square_size,
            height=8 * self.square_size,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_square_click)

        # Bottom Status Pill under the board
        status_bar = tk.Frame(left_col, bg=BG_CARD, padx=12, pady=8, highlightbackground="#334155", highlightthickness=1)
        status_bar.pack(fill=tk.X, pady=(12, 0))
        tk.Label(
            status_bar,
            textvariable=self.status_var,
            bg=BG_CARD,
            fg=ACCENT_BLUE,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        # Right Side: Controls, Score Breakdown & Plain-English Coach Feed
        right_col = tk.Frame(container, bg=BG_MAIN, width=420)
        right_col.grid(row=0, column=1, sticky="nsew")

        # 1. Mode Switcher Card
        mode_card = self._make_card(right_col, "Choose Your Mode")
        mode_card.pack(fill=tk.X, pady=(0, 10))

        rb_style = dict(
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            selectcolor=BG_MAIN,
            activebackground=BG_CARD,
            activeforeground=TEXT_PRIMARY,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        tk.Radiobutton(
            mode_card,
            text="Coach Mode — Explain moves & highlight best plays",
            variable=self.mode_var,
            value="tutor",
            command=self._on_mode_change,
            **rb_style,
        ).pack(anchor="w")
        tk.Radiobutton(
            mode_card,
            text="Standard Match — Play against the AI on your own",
            variable=self.mode_var,
            value="play",
            command=self._on_mode_change,
            **rb_style,
        ).pack(anchor="w", pady=(4, 0))

        # 2. Difficulty & Action Buttons Card
        ctrl_card = self._make_card(right_col, "Game Controls & AI Skill")
        ctrl_card.pack(fill=tk.X, pady=(0, 10))

        diff_row = tk.Frame(ctrl_card, bg=BG_CARD)
        diff_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(diff_row, text="AI Level:", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        for d, label in [(1, "Beginner"), (2, "Casual"), (3, "Challenging")]:
            tk.Radiobutton(
                diff_row,
                text=label,
                variable=self.depth_var,
                value=d,
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                selectcolor=BG_MAIN,
                activebackground=BG_CARD,
                activeforeground=TEXT_PRIMARY,
                font=("Segoe UI", 9),
                cursor="hand2",
            ).pack(side=tk.LEFT, padx=(10, 0))

        btn_row = tk.Frame(ctrl_card, bg=BG_CARD)
        btn_row.pack(fill=tk.X)
        self._make_button(btn_row, "Show Hint", self._request_hint, bg="#0284C7").pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4)
        )
        self._make_button(btn_row, "Undo Move", self._undo_turn).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=4
        )
        self._make_button(btn_row, "New Game", self._reset_game).pack(
            side=tk.RIGHT, expand=True, fill=tk.X, padx=(4, 0)
        )

        # 3. Simple Position Breakdown Card
        score_card = self._make_card(right_col, "Who Is Winning & Why")
        score_card.pack(fill=tk.X, pady=(0, 10))
        self.heur_label = tk.Label(
            score_card,
            text="Pieces: Even  |  Center: Even  |  Positioning: Even",
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            font=("Segoe UI", 9),
        )
        self.heur_label.pack(anchor="w")

        # 4. Readable Coach & Move Story Feed
        feed_card = self._make_card(right_col, "Coach & Move Story")
        feed_card.pack(fill=tk.BOTH, expand=True)

        text_frame = tk.Frame(feed_card, bg=BG_MAIN)
        text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.log_text = tk.Text(
            text_frame,
            width=48,
            height=17,
            font=("Segoe UI", 9),
            bg=BG_MAIN,
            fg=TEXT_PRIMARY,
            wrap=tk.WORD,
            padx=10,
            pady=10,
            bd=0,
            yscrollcommand=scrollbar.set,
            state=tk.DISABLED,
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)

        # Styled tags for readable hierarchy in the feed
        self.log_text.tag_configure("great", foreground=ACCENT_GREEN, font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("good", foreground="#4ADE80", font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("warn", foreground=ACCENT_AMBER, font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("mistake", foreground="#FB923C", font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("blunder", foreground=ACCENT_RED, font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("tip", foreground=ACCENT_BLUE, font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("ai_tag", foreground="#C084FC", font=("Segoe UI", 9, "bold"))
        self.log_text.tag_configure("body", foreground=TEXT_PRIMARY, font=("Segoe UI", 9))
        self.log_text.tag_configure("muted", foreground=TEXT_MUTED, font=("Segoe UI", 8))

    def _append_entry(self, badge_text, badge_tag, body_text):
        self.log_text.config(state=tk.NORMAL)
        if badge_text:
            self.log_text.insert(tk.END, f"[{badge_text}] ", badge_tag)
        self.log_text.insert(tk.END, body_text + "\n", "body")
        self.log_text.insert(tk.END, "─" * 44 + "\n", "muted")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _update_eval_bar(self, white_cp):
        self.eval_canvas.delete("all")
        h = 8 * self.square_size - 34
        clamped = max(-800, min(800, white_cp))
        white_ratio = 0.5 + (clamped / 1600.0)
        split_y = int(h * (1.0 - white_ratio))

        self.eval_canvas.create_rectangle(0, 0, 18, split_y, fill="#334155", outline="")
        self.eval_canvas.create_rectangle(0, split_y, 18, h, fill="#F8FAFC", outline="")
        self.eval_canvas.create_line(0, h // 2, 18, h // 2, fill=ACCENT_BLUE, width=2)

        b = self.engine.evaluate_breakdown(self.board)
        mat_pts = b["material"] / 100.0
        pos_pts = (b["positioning"] + b["king_safety"]) / 100.0
        ctr_pts = b["center_control"] / 100.0

        def fmt(val):
            if abs(val) < 0.2:
                return "Even"
            return f"+{val:.1f}" if val > 0 else f"{val:.1f}"

        self.heur_label.config(
            text=f"Pieces: {fmt(mat_pts)}   |   Center Control: {fmt(ctr_pts)}   |   Positioning: {fmt(pos_pts)}"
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
                color = SQ_LIGHT if is_light else SQ_DARK

                if self.last_move and sq in (self.last_move.from_square, self.last_move.to_square):
                    color = SQ_LAST_LIGHT if is_light else SQ_LAST_DARK
                if self.hint_move:
                    if sq == self.hint_move.from_square:
                        color = SQ_HINT_FROM
                    elif sq == self.hint_move.to_square:
                        color = SQ_HINT_TO
                if self.selected_square == sq:
                    color = SQ_SELECTED

                self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

                # Clean rank & file labels in contrasting square color
                label_color = SQ_DARK if is_light else SQ_LIGHT
                if file == 0:
                    self.canvas.create_text(
                        x0 + 8, y0 + 11, text=str(8 - rank), font=("Segoe UI", 8, "bold"), fill=label_color
                    )
                if rank == 7:
                    self.canvas.create_text(
                        x1 - 8, y1 - 9, text=chr(ord("a") + file), font=("Segoe UI", 8, "bold"), fill=label_color
                    )

                # Subtle move indicator dot or capture ring
                if sq in self.legal_targets:
                    cx, cy = x0 + sq_sz // 2, y0 + sq_sz // 2
                    if self.board.piece_at(sq):
                        self.canvas.create_oval(
                            x0 + 5, y0 + 5, x1 - 5, y1 - 5, outline="#0284C7", width=3
                        )
                    else:
                        self.canvas.create_oval(
                            cx - 9, cy - 9, cx + 9, cy + 9, fill="#0284C7", outline=""
                        )

                # Crisp piece rendering with drop shadow so White pieces pop cleanly
                piece = self.board.piece_at(sq)
                if piece:
                    glyph = PIECE_GLYPHS[piece.piece_type]
                    cx, cy = x0 + sq_sz // 2, y0 + sq_sz // 2
                    if piece.color == chess.WHITE:
                        # Subtle dark outline offsets for crisp white piece visibility
                        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (1, 2)]:
                            self.canvas.create_text(
                                cx + dx, cy + dy, text=glyph, font=("Segoe UI Symbol", 38), fill="#1E293B"
                            )
                        self.canvas.create_text(
                            cx, cy, text=glyph, font=("Segoe UI Symbol", 38), fill="#FFFFFF"
                        )
                    else:
                        self.canvas.create_text(
                            cx + 1, cy + 2, text=glyph, font=("Segoe UI Symbol", 38), fill="#94A3B8"
                        )
                        self.canvas.create_text(
                            cx, cy, text=glyph, font=("Segoe UI Symbol", 38), fill="#111827"
                        )

    def _on_mode_change(self):
        if self.mode_var.get() == "tutor":
            self._append_entry("COACH MODE", "tip", "Live coaching is on! I will explain every move and highlight good ideas.")
            if not self.board.is_game_over() and self.board.turn == chess.WHITE:
                self._request_hint()
        else:
            self.hint_move = None
            self._draw_board()
            self._append_entry("STANDARD MATCH", "tip", "Playing on your own now. Click 'Show Hint' anytime if you want advice.")

    def _show_tutor_opening_tip(self):
        self._append_entry(
            "WELCOME",
            "tip",
            "You play as White. Good opening goals:\n"
            "1. Move a center Pawn forward (like e2 to e4).\n"
            "2. Bring your Knights and Bishops out early.\n"
            "3. Castle your King into safety.",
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
            self._append_entry("COACH HINT", "tip", explanation)

    def _on_square_click(self, event):
        if self.ai_thinking or self.board.is_game_over() or self.board.turn != chess.WHITE:
            return

        file = event.x // self.square_size
        rank = 7 - (event.y // self.square_size)
        if not (0 <= file <= 7 and 0 <= rank <= 7):
            return

        clicked_sq = chess.square(file, rank)

        if self.selected_square is not None and clicked_sq in self.legal_targets:
            move = chess.Move(self.selected_square, clicked_sq)
            piece = self.board.piece_at(self.selected_square)
            if piece and piece.piece_type == chess.PAWN and chess.square_rank(clicked_sq) == 7:
                move = chess.Move(self.selected_square, clicked_sq, promotion=chess.QUEEN)

            self._execute_player_move(move)
            return

        piece = self.board.piece_at(clicked_sq)
        if piece and piece.color == chess.WHITE:
            self.selected_square = clicked_sq
            self.legal_targets = {
                m.to_square for m in self.board.legal_moves if m.from_square == clicked_sq
            }
            self.status_var.set("Click a highlighted circle to move there.")
        else:
            self.selected_square = None
            self.legal_targets = set()
            self.status_var.set("Your turn — click any white piece to move.")

        self._draw_board()

    def _execute_player_move(self, move):
        depth = self.depth_var.get()
        if self.mode_var.get() == "tutor":
            review = self.tutor.review_player_move(self.board, move, depth=depth)
            self._append_entry(review["badge"], review["tag"], review["summary"] + review["details"])
        else:
            plain = self.tutor.format_move_plain(self.board, move)
            self._append_entry("YOU", "good", plain)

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
        self.status_var.set("AI is planning its reply...")
        self.root.after(140, self._execute_ai_move)

    def _execute_ai_move(self):
        depth = self.depth_var.get()
        ai_move, white_score, _ = self.engine.choose_best_move(self.board, depth=depth)
        if ai_move:
            plain_ai = self.tutor.format_move_plain(self.board, ai_move)
            self.board.push(ai_move)
            self.last_move = ai_move
            self._append_entry("AI MOVE", "ai_tag", plain_ai)

        self.ai_thinking = False
        self._draw_board()
        self._update_eval_bar(self.engine.evaluate_white(self.board))

        if self._check_game_over():
            return

        if self.board.is_check():
            self.status_var.set("Check! Your King is under attack — move or block to protect it.")
        else:
            self.status_var.set("Your turn — click any white piece to move.")

        if self.mode_var.get() == "tutor":
            best_move, explanation, _ = self.tutor.suggest_next_move(self.board, depth=depth)
            if best_move:
                self.hint_move = best_move
                self._draw_board()
                self._append_entry("NEXT IDEA", "tip", explanation)

    def _check_game_over(self):
        if self.board.is_game_over():
            outcome = self.board.outcome()
            if outcome and outcome.winner == chess.WHITE:
                msg = "Checkmate! You beat the AI!"
            elif outcome and outcome.winner == chess.BLACK:
                msg = "Checkmate! The AI won this round."
            else:
                msg = "Draw game — neither side can force a win."
            self.status_var.set(msg)
            self._append_entry("GAME OVER", "tip", msg)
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
        self.status_var.set("Undid your last turn. Your move!")
        self._append_entry("UNDO", "muted", "Took back the last turn so you can try a different move.")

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
        self.status_var.set("New game started — click any white piece to move.")
        if self.mode_var.get() == "tutor":
            self._show_tutor_opening_tip()


def launch_gui():
    root = tk.Tk()
    ChessApp(root)
    root.mainloop()