"""Two-player game controller. Coordinates are zero-based (row, column)."""

import movement
import walls as wall_rules
from movement import BOARD_SIZE, WALL_SIZE, EMPTY, PLAYER_1, PLAYER_2

MOVE = "MOVE"
WALL = "WALL"


class GameState:
    def __init__(self, size=9, wall_count=10):
        if type(size) is not int or size not in (5, 7, 9, 11, 13):
            raise ValueError("Choose an odd board size from 5 to 13.")
        if type(wall_count) is not int or not 0 <= wall_count <= 30:
            raise ValueError("Wall count must be 0 to 30.")
        self.size = size
        self.wall_count = wall_count
        self.reset()

    def reset(self):
        """Start a fresh game and discard all previous actions."""
        self.board = [[EMPTY] * self.size for _ in range(self.size)]
        self.walls = [[EMPTY] * (self.size-1) for _ in range(self.size-1)]

        center = self.size // 2
        self.player1_pos = (0, center)
        self.player2_pos = (self.size - 1, center)
        self.board[0][center] = PLAYER_1
        self.board[-1][center] = PLAYER_2

        self.player1_walls = self.wall_count
        self.player2_walls = self.wall_count
        self.current_player = PLAYER_1
        self.winner = None
        self.history = []

    @property
    def current_position(self):
        if self.current_player == PLAYER_1:
            return self.player1_pos
        return self.player2_pos

    @property
    def remaining_walls(self):
        if self.current_player == PLAYER_1:
            return self.player1_walls
        return self.player2_walls

    def switch_turn(self):
        """Internal step after a successful non-winning action."""
        if self.current_player == PLAYER_1:
            self.current_player = PLAYER_2
        else:
            self.current_player = PLAYER_1

    def check_winner(self):
        """Return the winner's ID or None without changing the game."""
        if self.player1_pos[0] == self.size - 1:
            return PLAYER_1
        if self.player2_pos[0] == 0:
            return PLAYER_2
        return None

    def is_terminal(self):
        return self.winner is not None

    def get_valid_moves(self):
        if self.is_terminal():
            return []
        return movement.get_valid_moves(
            self.board, self.walls, self.current_position
        )

    def get_valid_walls(self):
        if self.is_terminal() or self.remaining_walls == 0:
            return []
        return wall_rules.get_valid_walls(
            self.walls, self.remaining_walls, self.player1_pos, self.player2_pos
        )

    def get_legal_actions(self):
        """Return all legal actions for the current player."""
        actions = [(MOVE, r, c) for r, c in self.get_valid_moves()]
        actions.extend(
            (WALL, r, c, orientation)
            for r, c, orientation in self.get_valid_walls()
        )
        return actions

    def apply_action(self, action):
        """Validate one action. Invalid actions leave all state unchanged."""
        if self.is_terminal() or not isinstance(action, tuple):
            return False
        if len(action) not in (3, 4):
            return False
        if any(type(value) is not int for value in action[1:]):
            return False

        if action[0] == MOVE and len(action) == 3:
            if action[1:] not in self.get_valid_moves():
                return False
        elif action[0] == WALL and len(action) == 4:
            _, r, c, orientation = action
            if not wall_rules.is_valid_wall_placement(
                self.walls, r, c, orientation, self.remaining_walls,
                self.player1_pos, self.player2_pos
            ):
                return False
        else:
            return False

        self._apply_legal_action(action)
        return True

    def _set_position(self, destination):
        """Keep the board and the current player's coordinates in sync."""
        old_r, old_c = self.current_position
        new_r, new_c = destination
        self.board[old_r][old_c] = EMPTY
        self.board[new_r][new_c] = self.current_player
        if self.current_player == PLAYER_1:
            self.player1_pos = destination
        else:
            self.player2_pos = destination

    def _apply_legal_action(self, action):
        """Search only: action must be legal in this exact state. No validation."""
        self.history.append((self.current_player, action, self.current_position))

        if action[0] == MOVE:
            self._set_position(action[1:])
        else:
            _, r, c, orientation = action
            self.walls[r][c] = orientation
            if self.current_player == PLAYER_1:
                self.player1_walls -= 1
            else:
                self.player2_walls -= 1

        self.winner = self.check_winner()
        if not self.is_terminal():
            self.switch_turn()

    def undo_action(self):
        """Reverse the last accepted action, including a winning move."""
        if not self.history:
            return False

        player, action, old_position = self.history.pop()
        self.current_player = player
        # Every accepted action starts from a non-terminal state.
        self.winner = None

        if action[0] == MOVE:
            self._set_position(old_position)
        else:
            _, r, c, _ = action
            self.walls[r][c] = EMPTY
            if player == PLAYER_1:
                self.player1_walls += 1
            else:
                self.player2_walls += 1

        return True
