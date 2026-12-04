import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

# Piece-Square Tables from White's perspective (a1 = index 0 .. h8 = index 63)
PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10,-20,-20, 10, 10,  5,
     5, -5,-10,  0,  0,-10, -5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5,  5, 10, 25, 25, 10,  5,  5,
    10, 10, 20, 30, 30, 20, 10, 10,
    50, 50, 50, 50, 50, 50, 50, 50,
     0,  0,  0,  0,  0,  0,  0,  0,
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_PST = [
     0,  0,  0,  5,  5,  0,  0,  0,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     5, 10, 10, 10, 10, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -10,  5,  5,  5,  5,  5,  0,-10,
      0,  0,  5,  5,  5,  5,  0, -5,
     -5,  0,  5,  5,  5,  5,  0, -5,
    -10,  0,  5,  5,  5,  5,  0,-10,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

KING_PST = [
     20, 30, 10,  0,  0, 10, 30, 20,
     20, 20,  0,  0,  0,  0, 20, 20,
    -10,-20,-20,-20,-20,-20,-20,-10,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
]

PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_PST,
}

CENTER_SQUARES = [chess.D4, chess.E4, chess.D5, chess.E5]


class ShannonChessEngine:
    """
    Minimax (Negamax) + Alpha-Beta Pruning engine inspired by Claude Shannon's
    1950 chess programming framework with explicit, decomposable heuristic terms.
    """

    def __init__(self, max_depth=3):
        self.max_depth = max_depth
        self.nodes_searched = 0

    def evaluate_breakdown(self, board):
        """
        Returns a dictionary of White-perspective centipawn scores across
        interpretable heuristic categories so Tutor Mode can explain positions.
        """
        if board.is_checkmate():
            score = -99999 if board.turn == chess.WHITE else 99999
            return {
                "material": 0,
                "positioning": 0,
                "center_control": 0,
                "king_safety": 0,
                "total": score,
            }

        if board.is_stalemate() or board.is_insufficient_material():
            return {
                "material": 0,
                "positioning": 0,
                "center_control": 0,
                "king_safety": 0,
                "total": 0,
            }

        material = 0
        positioning = 0
        center_control = 0
        king_safety = 0

        for sq, piece in board.piece_map().items():
            val = PIECE_VALUES[piece.piece_type]
            pst = PST_MAP[piece.piece_type]
            pst_idx = sq if piece.color == chess.WHITE else chess.square_mirror(sq)
            pos_val = pst[pst_idx]

            if piece.color == chess.WHITE:
                material += val
                if piece.piece_type == chess.KING:
                    king_safety += pos_val
                else:
                    positioning += pos_val
            else:
                material -= val
                if piece.piece_type == chess.KING:
                    king_safety -= pos_val
                else:
                    positioning -= pos_val

        # Center square attack bonus (Shannon's mobility / center control term)
        for c_sq in CENTER_SQUARES:
            w_attackers = len(board.attackers(chess.WHITE, c_sq))
            b_attackers = len(board.attackers(chess.BLACK, c_sq))
            center_control += (w_attackers - b_attackers) * 12

        total = material + positioning + center_control + king_safety
        return {
            "material": material,
            "positioning": positioning,
            "center_control": center_control,
            "king_safety": king_safety,
            "total": total,
        }

    def evaluate_white(self, board):
        return self.evaluate_breakdown(board)["total"]

    def _order_moves(self, board):
        """Orders captures and promotions first to maximize Alpha-Beta pruning."""
        scored_moves = []
        for move in board.legal_moves:
            score = 0
            if board.is_capture(move):
                victim = board.piece_at(move.to_square)
                attacker = board.piece_at(move.from_square)
                victim_val = PIECE_VALUES[victim.piece_type] if victim else 100
                attacker_val = PIECE_VALUES[attacker.piece_type] if attacker else 100
                score += 10 * victim_val - attacker_val
            if move.promotion:
                score += PIECE_VALUES[move.promotion]
            if board.gives_check(move):
                score += 50
            scored_moves.append((score, move))

        scored_moves.sort(key=lambda item: item[0], reverse=True)
        return [m for _, m in scored_moves]

    def _negamax(self, board, depth, alpha, beta):
        self.nodes_searched += 1

        if depth == 0 or board.is_game_over():
            white_eval = self.evaluate_white(board)
            return white_eval if board.turn == chess.WHITE else -white_eval

        best_val = -1000000
        for move in self._order_moves(board):
            board.push(move)
            val = -self._negamax(board, depth - 1, -beta, -alpha)
            board.pop()

            if val > best_val:
                best_val = val
            if val > alpha:
                alpha = val
            if alpha >= beta:
                break

        return best_val

    def choose_best_move(self, board, depth=None):
        """
        Finds the best legal move for the side to move and returns:
        (best_move, white_centipawn_score, ranked_candidates)
        """
        search_depth = depth if depth is not None else self.max_depth
        self.nodes_searched = 0

        legal_moves = self._order_moves(board)
        if not legal_moves:
            return None, self.evaluate_white(board), []

        candidates = []
        alpha = -1000000
        beta = 1000000

        for move in legal_moves:
            board.push(move)
            val = -self._negamax(board, search_depth - 1, -beta, -alpha)
            board.pop()

            white_score = val if board.turn == chess.WHITE else -val
            candidates.append((move, val, white_score))
            if val > alpha:
                alpha = val

        candidates.sort(key=lambda item: item[1], reverse=True)
        best_move, _, best_white_score = candidates[0]
        return best_move, best_white_score, candidates