from movement import *


# ==========================================
# INITIALIZATION
# ==========================================

def initialize():

    board = [
        [EMPTY for _ in range(BOARD_SIZE)]
        for _ in range(BOARD_SIZE)
    ]

    walls = [
        [EMPTY for _ in range(WALL_SIZE)]
        for _ in range(WALL_SIZE)
    ]

    return board, walls


# ==========================================
# TEST HELPER
# ==========================================

def check_moves(test_name, board, walls,
                position, expected):

    actual = get_valid_moves(
        board, walls, position
    )

    print(f"\n{test_name}")
    print("Expected:", expected)
    print("Actual:  ", actual)

    assert sorted(actual) == sorted(expected), (
        f"{test_name} FAILED"
    )

    print("PASSED")


# ==========================================
# TEST 1: NORMAL MOVEMENT
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[8][4] = PLAYER_2

check_moves(
    "Test 1: Normal Movement",
    board, walls, (3, 3),
    [(2, 3), (4, 3), (3, 4), (3, 2)]
)


# ==========================================
# TEST 2: BOARD BOUNDARIES
# ==========================================

board, walls = initialize()

board[0][0] = PLAYER_1
board[8][4] = PLAYER_2

check_moves(
    "Test 2: Corner Position",
    board, walls, (0, 0),
    [(1, 0), (0, 1)]
)


# ==========================================
# TEST 3: HORIZONTAL WALL
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[8][4] = PLAYER_2

walls[2][3] = HORIZONTAL

check_moves(
    "Test 3: North Blocked",
    board, walls, (3, 3),
    [(4, 3), (3, 4), (3, 2)]
)


# ==========================================
# TEST 4: MULTIPLE WALLS
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[8][4] = PLAYER_2

walls[2][3] = HORIZONTAL
walls[3][2] = VERTICAL

check_moves(
    "Test 4: North and West Blocked",
    board, walls, (3, 3),
    [(4, 3), (3, 4)]
)


# ==========================================
# TEST 5: STRAIGHT JUMP
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[2][3] = PLAYER_2

check_moves(
    "Test 5: Straight Jump",
    board, walls, (3, 3),
    [(1, 3), (4, 3), (3, 4), (3, 2)]
)


# ==========================================
# TEST 6: DIAGONAL JUMP
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[2][3] = PLAYER_2

walls[1][3] = HORIZONTAL

check_moves(
    "Test 6: Diagonal Jump",
    board, walls, (3, 3),
    [(2, 4), (2, 2), (4, 3), (3, 4), (3, 2)]
)


# ==========================================
# TEST 7: ONE DIAGONAL BLOCKED
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[2][3] = PLAYER_2

walls[1][3] = HORIZONTAL
walls[2][3] = VERTICAL

check_moves(
    "Test 7: East Side Blocked",
    board, walls, (3, 3),
    [(2, 2), (4, 3), (3, 2)]
)


# ==========================================
# TEST 8: WALL BETWEEN PLAYERS
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[2][3] = PLAYER_2

walls[2][3] = HORIZONTAL

check_moves(
    "Test 8: Opponent Behind Wall",
    board, walls, (3, 3),
    [(4, 3), (3, 4), (3, 2)]
)


# ==========================================
# TEST 9: DIAGONAL AT BOARD EDGE
# ==========================================

board, walls = initialize()

board[1][3] = PLAYER_1
board[0][3] = PLAYER_2

check_moves(
    "Test 9: Board Edge Jump",
    board, walls, (1, 3),
    [(0, 4), (0, 2), (2, 3), (1, 4), (1, 2)]
)


# ==========================================
# TEST 10: EXECUTE MOVEMENT
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[8][4] = PLAYER_2

assert move_pawn(
    board, walls, (3, 3), (3, 4)
)

assert board[3][3] == EMPTY
assert board[3][4] == PLAYER_1

print("\nTest 10: Execute Movement PASSED")


# ==========================================
# TEST 11: REJECT ILLEGAL MOVEMENT
# ==========================================

board, walls = initialize()

board[3][3] = PLAYER_1
board[8][4] = PLAYER_2

assert not move_pawn(
    board, walls, (3, 3), (5, 5)
)

assert board[3][3] == PLAYER_1
assert board[5][5] == EMPTY

print("\nTest 11: Illegal Movement PASSED")

print("\nALL TESTS PASSED")