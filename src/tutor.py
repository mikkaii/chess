import chess
from engine import PIECE_VALUES, CENTER_SQUARES

PIECE_NAMES = {
    chess.PAWN: "Pawn",
    chess.KNIGHT: "Knight",
    chess.BISHOP: "Bishop",
    chess.ROOK: "Rook",
    chess.QUEEN: "Queen",
    chess.KING: "King",
}


class ChessTutor:
    """
    Translates board evaluations and chess moves into plain, beginner-friendly
    English with zero algebraic notation or technical jargon.
    """

    def __init__(self, engine):
        self.engine = engine

    def format_move_plain(self, board, move):
        """Converts a move into a clear sentence like 'Knight from g1 to f3'."""
        piece = board.piece_at(move.from_square)
        piece_name = PIECE_NAMES[piece.piece_type] if piece else "Piece"
        from_sq = chess.square_name(move.from_square)
        to_sq = chess.square_name(move.to_square)

        if board.is_castling(move):
            side = "Kingside (short)" if chess.square_file(move.to_square) == 6 else "Queenside (long)"
            return f"Castle {side} — tuck the King to {to_sq}"

        if board.is_capture(move):
            captured = board.piece_at(move.to_square)
            cap_name = PIECE_NAMES[captured.piece_type] if captured else "Pawn"
            text = f"{piece_name} on {from_sq} captures {cap_name} on {to_sq}"
        else:
            text = f"{piece_name} from {from_sq} to {to_sq}"

        if move.promotion:
            promo_name = PIECE_NAMES[move.promotion]
            text += f" (promotes to {promo_name})"

        if board.gives_check(move):
            text += " — Check!"

        return text

    def _describe_move_reasons(self, board, move):
        """Explains why a move helps or hurts in everyday language."""
        reasons = []
        piece = board.piece_at(move.from_square)
        piece_name = PIECE_NAMES[piece.piece_type] if piece else "Piece"
        to_name = chess.square_name(move.to_square)

        if board.is_castling(move):
            reasons.append("moves your King out of the center into a safe corner and brings your Rook into play")

        if board.is_capture(move):
            captured = board.piece_at(move.to_square)
            cap_name = PIECE_NAMES[captured.piece_type] if captured else "Pawn"
            reasons.append(f"wins the opponent's {cap_name} on {to_name}")

        if move.promotion:
            promo_name = PIECE_NAMES[move.promotion]
            reasons.append(f"upgrades your Pawn into a powerful {promo_name}")

        if board.gives_check(move):
            reasons.append("forces the enemy King to respond to a direct threat")

        # Opening development check
        if piece and piece.piece_type in (chess.KNIGHT, chess.BISHOP):
            from_rank = chess.square_rank(move.from_square)
            if (piece.color == chess.WHITE and from_rank == 0) or (
                piece.color == chess.BLACK and from_rank == 7
            ):
                reasons.append(f"brings your {piece_name} out from its starting row into the game")

        if move.to_square in CENTER_SQUARES:
            reasons.append(f"controls the middle of the board ({to_name})")

        # Simulate move to check if piece is left unprotected or walking into a trap
        board.push(move)
        attackers = board.attackers(board.turn, move.to_square)
        defenders = board.attackers(not board.turn, move.to_square)
        if attackers and piece:
            min_attacker_val = min(
                PIECE_VALUES[board.piece_at(sq).piece_type] for sq in attackers
            )
            my_val = PIECE_VALUES[piece.piece_type]
            if not defenders:
                reasons.append(f"Watch out: your {piece_name} on {to_name} has no backup and can be captured for free")
            elif min_attacker_val < my_val:
                reasons.append(
                    f"Watch out: a less valuable enemy piece can capture your {piece_name} on {to_name}"
                )
        board.pop()

        if not reasons:
            reasons.append(f"moves your {piece_name} to a more active square ({to_name})")

        return reasons

    def _advantage_summary(self, white_cp):
        pts = white_cp / 100.0
        if abs(pts) < 0.35:
            return "Even game (0.0)"
        elif pts > 0:
            return f"You are ahead (+{pts:.1f} pts)"
        else:
            return f"AI is ahead ({pts:.1f} pts)"

    def suggest_next_move(self, board, depth=2):
        """Recommends the best move in plain English."""
        best_move, white_score, candidates = self.engine.choose_best_move(board, depth=depth)
        if best_move is None:
            return None, "The game is over — there are no moves left.", []

        plain_move = self.format_move_plain(board, best_move)
        reasons = self._describe_move_reasons(board, best_move)
        reason_text = "; ".join(reasons)
        explanation = (
            f"Try moving: {plain_move}\n"
            f"Why it helps: It {reason_text}."
        )
        return best_move, explanation, candidates[:3]

    def review_player_move(self, board_before, player_move, depth=2):
        """Grades the user's move without chess jargon."""
        best_move, best_white_score, _ = self.engine.choose_best_move(board_before, depth=depth)
        player_plain = self.format_move_plain(board_before, player_move)
        player_reasons = self._describe_move_reasons(board_before, player_move)

        best_plain = self.format_move_plain(board_before, best_move)
        best_reasons = self._describe_move_reasons(board_before, best_move)

        board_after = board_before.copy()
        board_after.push(player_move)
        _, after_white_score, _ = self.engine.choose_best_move(board_after, depth=max(1, depth - 1))

        cp_loss = max(0, best_white_score - after_white_score)

        if player_move == best_move or cp_loss <= 25:
            badge = "GREAT MOVE"
            tag = "great"
        elif cp_loss <= 75:
            badge = "GOOD MOVE"
            tag = "good"
        elif cp_loss <= 160:
            badge = "SO-SO MOVE"
            tag = "warn"
        elif cp_loss <= 320:
            badge = "MISTAKE"
            tag = "mistake"
        else:
            badge = "BLUNDER"
            tag = "blunder"

        summary = f"You moved: {player_plain}\n"
        details = f"What happened: {', '.join(player_reasons)}. ({self._advantage_summary(after_white_score)})"

        if badge in ("SO-SO MOVE", "MISTAKE", "BLUNDER") and best_move != player_move:
            details += (
                f"\nStronger option: {best_plain} — because it {', '.join(best_reasons)}."
            )

        return {
            "badge": badge,
            "tag": tag,
            "summary": summary,
            "details": details,
            "best_move": best_move,
            "eval_white": after_white_score,
        }