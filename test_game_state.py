"""Run with python -m unittest -v test_game_state"""
import unittest
from copy import deepcopy
from game_state import GameState, MOVE, WALL
from movement import EMPTY, PLAYER_1, PLAYER_2, HORIZONTAL, VERTICAL


class GameStateTests(unittest.TestCase):
    def setUp(self):
        self.game = GameState()

    def play(self, *actions):
        for action in actions:
            self.assertTrue(self.game.apply_action(action), action)

    def reject(self, action):
        before = deepcopy(vars(self.game))
        self.assertFalse(self.game.apply_action(action))
        self.assertEqual(vars(self.game), before)

    def test_opening(self):
        g = self.game
        self.assertEqual(g.current_player, PLAYER_1)
        self.assertEqual(g.current_position, (0, 4))
        self.assertEqual(g.remaining_walls, 10)
        self.assertEqual(len(g.get_valid_moves()), 3)
        self.assertEqual(len(g.get_valid_walls()), 128)
        self.assertFalse(g.undo_action())

    def test_all_opening_actions_round_trip(self):
        g = self.game
        before = deepcopy(vars(g))
        actions = g.get_legal_actions()
        self.assertEqual(len(actions), 131)
        self.assertEqual(len(set(actions)), 131)
        self.assertEqual(vars(g), before)
        for action in actions:
            self.play(action)
            self.assertEqual(g.current_player, PLAYER_2)
            self.assertTrue(g.undo_action())
            self.assertEqual(vars(g), before, action)

    def test_move_and_wall(self):
        g = self.game
        self.play((MOVE, 1, 4), (WALL, 1, 4, HORIZONTAL))
        self.assertEqual(g.board[0][4], EMPTY)
        self.assertEqual(g.board[1][4], PLAYER_1)
        self.assertEqual(g.player1_pos, (1, 4))
        self.assertEqual(g.walls[1][4], HORIZONTAL)
        self.assertEqual((g.player1_walls, g.player2_walls), (10, 9))
        self.reject((MOVE, 2, 4))
        self.reject((WALL, 1, 4, VERTICAL))
        self.reject((WALL, 1, 3, HORIZONTAL))
        self.assertTrue(g.undo_action())
        self.assertEqual(g.current_player, PLAYER_2)
        self.assertEqual(g.player2_walls, 10)
        self.assertTrue(g.undo_action())
        self.assertEqual(vars(g), vars(GameState()))

    def test_invalid_inputs(self):
        for action in [(), None, (MOVE, 8, 4), (MOVE, 1.0, 4),
                       (WALL, -1, 0, VERTICAL), (WALL, 0, 0, 8),
                       (WALL, 1, 1), ('PASS', 0, 0)]:
            self.reject(action)

    def test_no_walls(self):
        self.game.player1_walls = 0
        self.assertEqual(self.game.get_valid_walls(), [])
        self.reject((WALL, 2, 3, VERTICAL))
        self.play((MOVE, 1, 4))

    def test_blocking_path(self):
        self.play((MOVE, 0, 3), (MOVE, 7, 4),
                  (MOVE, 0, 2), (MOVE, 6, 4),
                  (MOVE, 0, 1), (MOVE, 5, 4),
                  (MOVE, 0, 0), (WALL, 0, 0, HORIZONTAL))
        self.reject((WALL, 0, 1, VERTICAL))

    def test_jump_and_undo(self):
        for i in range(1, 4):
            self.play((MOVE, i, 4), (MOVE, 8-i, 4))
        self.play((MOVE, 4, 4))
        before = deepcopy(vars(self.game))
        self.play((MOVE, 3, 4))
        self.assertEqual(self.game.board[4][4], PLAYER_1)
        self.assertTrue(self.game.undo_action())
        self.assertEqual(vars(self.game), before)

    def check_finish(self, winner, action):
        g = self.game
        before = deepcopy(vars(g))
        self.play(action)
        self.assertTrue(g.is_terminal())
        self.assertEqual(g.winner, winner)
        self.assertEqual(g.current_player, winner)
        self.assertEqual(g.get_legal_actions(), [])
        self.reject((WALL, 2, 2, VERTICAL))
        self.assertTrue(g.undo_action())
        self.assertEqual(vars(g), before)

    def test_player1_win(self):
        for i in range(1, 8):
            self.play((MOVE, i, 4), (MOVE, 8, 5 if i % 2 else 6))
        self.check_finish(PLAYER_1, (MOVE, 8, 4))

    def test_player2_win(self):
        for i in range(1, 8):
            self.play((MOVE, 0, 5 if i % 2 else 6), (MOVE, 8-i, 4))
        self.play((MOVE, 0, 6))
        self.check_finish(PLAYER_2, (MOVE, 0, 4))

    def test_reset(self):
        self.play((WALL, 3, 3, VERTICAL), (MOVE, 7, 4))
        self.game.reset()
        self.assertEqual(vars(self.game), vars(GameState()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
