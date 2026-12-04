# Shannon Chess — Play vs AI & Interactive Tutor

A desktop chess application and coaching system built in Python, grounded in Claude Shannon's 1950 framework for computer chess (*"Programming a Computer for Playing Chess"*). Instead of relying on an opaque neural network, the engine evaluates positions using explicit, decomposable heuristic terms—allowing the built-in **Coach Mode** to grade player moves, warn against undefended pieces, and explain tactical and positional ideas in plain English.

## Features

- **Negamax & Alpha-Beta Search Engine (`src/engine.py`):**
  - Implements depth-configurable Negamax search with Alpha-Beta pruning and move ordering (prioritizing captures, promotions, and checks).
  - Evaluates positions across four interpretable components: **Material**, **Piece Positioning (Piece-Square Tables)**, **Center Control**, and **King Safety**.
  - Enforces full FIDE rules—including castling, *en passant*, pawn promotion, pins, check, checkmate, and stalemate—via `python-chess`.
- **Plain-English AI Coach (`src/tutor.py`):**
  - Translates algebraic chess notation into clear, readable descriptions (e.g., *"Knight from g1 to f3"* or *"Castle Kingside — tuck the King to g1"*).
  - Grades every player move (`GREAT MOVE`, `GOOD MOVE`, `SO-SO MOVE`, `MISTAKE`, or `BLUNDER`) by comparing its post-move evaluation against the engine's optimal line.
  - Detects hanging pieces, vulnerable exchanges, center-square control, early piece development, and checks, offering an alternative move with an explanation whenever a stronger play was missed.
- **Interactive Desktop Interface (`src/gui.py`):**
  - **Two Playable Modes:** Switch between **Coach Mode** (automatic move reviews, plain-English feedback, and highlighted next-move suggestions) and **Standard Match** (play independently with on-demand hints and move undo).
  - **Visual Board Overlays:** Highlights the previous move, legal destination dots, capture rings, and recommended hint origin/target squares, paired with a live advantage meter and position breakdown bar.

## Outputs

![Shannon Chess Desktop Interface](Chess_gui.png)

## Project Structure

```text
chess/
├── src/
│   ├── engine.py         # Negamax + Alpha-Beta pruning search and decomposable heuristic evaluator
│   ├── tutor.py          # Jargon-free move translator, move grader, and tactical feedback generator
│   ├── gui.py            # Tkinter desktop GUI with advantage meter, board highlights, and coaching feed
│   └── main.py           # Application entry point
├── Chess_gui.png         # Screenshot of the interactive chess board and AI coach feed
├── requirements.txt      # chess (python-chess)
└── README.md