# Crossing — Quoridor with Classical AI

## Game Description

Crossing is a two-player Quoridor desktop game developed using Python and Tkinter. The objective is to reach the opposite side of the board before the opponent. The standard game uses a 9 × 9 board with 10 walls per player. On each turn, a player moves their pawn or places a wall. Walls cannot overlap, cross, or completely block either player's path to the goal. Breadth-first search (BFS) is used to validate paths.

The game supports two modes: Human vs Human (Local) and Human vs Computer, with three AI difficulty levels:

- **Easy:** Random legal actions.
- **Medium:** Minimax with a fixed search depth of 3.
- **Hard:** Minimax with alpha-beta pruning, iterative deepening and a transposition table, with a two-second time budget per move.

Bonus features include undo and redo, saving and loading games, and custom board sizes and wall counts.

## Screenshots

![Main game screen](docs/screenshot_opening.png)

![Wall placement](docs/screenshot_wall.png)

![Human vs Computer](docs/screenshot_ai.png)

## Installation and Running

1. Install Python 3.10 or newer with Tkinter. No additional Python packages are required. On Debian/Ubuntu, install `python3-tk` if needed.
2. Clone the repository:

   ```bash
   git clone https://github.com/moabdou999/Quoridor-with-Classical-AI.git
   cd Quoridor-with-Classical-AI
   ```

3. Run the application:

   ```bash
   python main.py
   ```

   On Windows, you can also double-click `Start_Quoridor.bat`.

## How to Play

Select Local, Easy, Medium, or Hard. Choose the board size (5, 7, 9, 11, or 13) and the number of walls per player (0–30), then click **New game**. Coral plays first; in Human vs Computer mode, Coral is the human player and Aqua is the computer.

| Control | Description |
| --- | --- |
| Pawn / M | Click a highlighted square to move or jump. |
| Horizontal / H | Hover and click to place a horizontal wall. |
| Vertical / V | Hover and click to place a vertical wall. |
| Undo / Ctrl+Z | Undo the previous action. |
| Redo / Ctrl+Y | Restore an undone action. |
| Save / Ctrl+S | Save the current game as a JSON file. |
| Load / Ctrl+O | Load a saved game. |
| Resume computer | Continue a paused computer turn when applicable. |
| New game | Start a new game with the selected settings. |

Green wall previews indicate legal placements; red previews indicate illegal placements.

## Demo Video

[Watch the demo video](https://drive.google.com/file/d/1r6k8OBoqm771z3FUj7uMF5QNEAqiTx5I/view)

## Attribution

The original game logic and AI algorithms implementation was provided by the team.  ChatGPT assisted with GUI development, experiments, and documentation.
