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
    Analyzes board states and player moves using Shannon's decomposable
    evaluation terms to provide plain-English coaching and move recommendations.
    """

    def __init__(self, engine):
        self.engine = engine

    def _describe_move_reasons(self, board, move):
        """Generates human-readable tactical and positional reasons for a move."""
        reasons = []
        san = board.san(move)
        piece = board.piece_at(move.from_square)
        piece_name = PIECE_NAMES[piece.piece_type] if piece else "Piece"
        to_name = chess.square_name(move.to_square)

        if board.is_castling(move):
            reasons.append("castles the King to safety and activates the Rook")

        if board.is_capture(move):
            captured = board.piece_at(move.to_square)
            cap_name = PIECE_NAMES[captured.piece_type] if captured else "Pawn"
            reasons.append(f"captures Black's {cap_name} on {to_name}")

        if move.promotion:
            promo_name = PIECE_NAMES[move.promotion]
            reasons.append(f"promotes a Pawn into a {promo_name}")

        if board.gives_check(move):
            reasons.append("puts the opponent's King in check")

        # Check opening development & center control
        if piece and piece.piece_type in (chess.KNIGHT, chess.BISHOP):
            from_rank = chess.square_rank(move.from_square)
            if (piece.color == chess.WHITE and from_rank == 0) or (
                piece.color == chess.BLACK and from_rank == 7
            ):
                reasons.append(f"develops the {piece_name} off the back rank toward active squares")

        if move.to_square in CENTER_SQUARES:
            reasons.append(f"occupies the key central square {to_name}")

        # Simulate move to check if landing square is undefended against a cheaper attacker
        board.push(move)
        attackers = board.attackers(board.turn, move.to_square)
        defenders = board.attackers(not board.turn, move.to_square)
        if attackers and piece:
            min_attacker_val = min(
                PIECE_VALUES[board.piece_at(sq).piece_type] for sq in attackers
            )
            my_val = PIECE_VALUES[piece.piece_type]
            if not defenders:
                reasons.append(f"WARNING: leaves the {piece_name} undefended on {to_name}")
            elif min_attacker_val < my_val:
                reasons.append(
                    f"WARNING: places the {piece_name} where a lower-value piece can capture it"
                )
        board.pop()

        if not reasons:
            reasons.append(f"improves {piece_name} positioning on {to_name}")

        return san, reasons

    def suggest_next_move(self, board, depth=2):
        """Recommends the best move in the current position with coaching notes."""
        best_move, white_score, candidates = self.engine.choose_best_move(board, depth=depth)
        if best_move is None:
            return None, "Game over — no legal moves available.", []

        san, reasons = self._describe_move_reasons(board, best_move)
        reason_text = "; ".join(reasons)
        explanation = (
            f"Recommended Move: {san} (Eval: {white_score / 100.0:+.2f})\n"
            f"Why: This move {reason_text}."
        )
        return best_move, explanation, candidates[:3]

    def review_player_move(self, board_before, player_move, depth=2):
        """
        Compares the user's move against the engine's optimal move and returns
        a grade, centipawn loss, coaching feedback, and the best move if missed.
        """
        best_move, best_white_score, _ = self.engine.choose_best_move(board_before, depth=depth)
        player_san, player_reasons = self._describe_move_reasons(board_before, player_move)
        best_san, best_reasons = self._describe_move_reasons(board_before, best_move)

        # Evaluate position after the player's move
        board_after = board_before.copy()
        board_after.push(player_move)
        _, after_white_score, _ = self.engine.choose_best_move(board_after, depth=max(1, depth - 1))

        # Centipawn loss from White's perspective
        cp_loss = max(0, best_white_score - after_white_score)

        if player_move == best_move or cp_loss <= 25:
            grade = "Best Move"
        elif cp_loss <= 75:
            grade = "Good Move"
        elif cp_loss <= 160:
            grade = "Inaccuracy"
        elif cp_loss <= 320:
            grade = "Mistake"
        else:
            grade = "Blunder"

        feedback_lines = [
            f"Your Move: {player_san}  [{grade} | Eval: {after_white_score / 100.0:+.2f}]",
            f"Effect: {', '.join(player_reasons)}.",
        ]

        if grade in ("Inaccuracy", "Mistake", "Blunder") and best_move != player_move:
            feedback_lines.append(
                f"Better was {best_san} ({best_white_score / 100.0:+.2f}): {', '.join(best_reasons)}."
            )

        return {
            "grade": grade,
            "cp_loss": cp_loss,
            "feedback": "\n".join(feedback_lines),
            "best_move": best_move,
            "eval_white": after_white_score,
        }