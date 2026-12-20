from walls import *
from pathfinding import shortest_path


# ==========================================
# INITIALIZATION
# ==========================================

walls = [[EMPTY] * WALL_SIZE for _ in range(WALL_SIZE)]

player1_pos = (0, 4)
player2_pos = (8, 4)

player1_walls = 10
player2_walls = 10


# ==========================================
# TEST 1: INITIAL SHORTEST PATH
# ==========================================

assert shortest_path(walls, player1_pos, 8) == 8
assert shortest_path(walls, player2_pos, 0) == 8

print("Test 1: Initial BFS PASSED")


# ==========================================
# TEST 2: INITIAL AVAILABLE WALLS
# ==========================================

available = get_valid_walls(
    walls,
    player1_walls,
    player1_pos,
    player2_pos
)

assert len(available) == 128

print("Test 2: Initial Wall Count PASSED")


# ==========================================
# TEST 3: VALID WALL PLACEMENT
# ==========================================

success, player1_walls = place_wall(
    walls, 3, 3, HORIZONTAL,
    player1_walls, player1_pos, player2_pos
)

assert success
assert walls[3][3] == HORIZONTAL
assert player1_walls == 9

print("Test 3: Valid Placement PASSED")


# ==========================================
# TEST 4: IDENTICAL WALL
# ==========================================

assert not is_valid_wall_geometry(
    walls, 3, 3, HORIZONTAL
)

print("Test 4: Identical Wall PASSED")


# ==========================================
# TEST 5: CROSSING WALL
# ==========================================

assert not is_valid_wall_geometry(
    walls, 3, 3, VERTICAL
)

print("Test 5: Crossing PASSED")


# ==========================================
# TEST 6: OVERLAPPING WALLS
# ==========================================

assert not is_valid_wall_geometry(
    walls, 3, 2, HORIZONTAL
)

assert not is_valid_wall_geometry(
    walls, 3, 4, HORIZONTAL
)

print("Test 6: Overlapping PASSED")


# ==========================================
# TEST 7: END-TO-END WALLS
# ==========================================

assert is_valid_wall_geometry(
    walls, 3, 5, HORIZONTAL
)

print("Test 7: End-to-End PASSED")


# ==========================================
# TEST 8: INVALID BOUNDARIES
# ==========================================

assert not is_valid_wall_geometry(
    walls, -1, 3, HORIZONTAL
)

assert not is_valid_wall_geometry(
    walls, 8, 3, VERTICAL
)

print("Test 8: Boundaries PASSED")


# ==========================================
# TEST 9: NO REMAINING WALLS
# ==========================================

assert not is_valid_wall_placement(
    walls, 5, 5, VERTICAL,
    0, player1_pos, player2_pos
)

print("Test 9: No Remaining Walls PASSED")


# ==========================================
# TEST 10: UNDO WALL
# ==========================================

player1_walls = undo_wall(
    walls, 3, 3, player1_walls
)

assert walls[3][3] == EMPTY
assert player1_walls == 10

print("Test 10: Undo Wall PASSED")


# ==========================================
# TEST 11: COMPLETELY BLOCKING PLAYER
# ==========================================

walls = [[EMPTY] * WALL_SIZE for _ in range(WALL_SIZE)]

player1_pos = (0, 0)
player2_pos = (8, 4)

# Block downward movement across columns 0 and 1
walls[0][0] = HORIZONTAL

# Attempt to close the remaining escape route
assert not is_valid_wall_placement(
    walls, 0, 1, VERTICAL,
    10, player1_pos, player2_pos
)

# Make sure temporary wall was removed
assert walls[0][1] == EMPTY

print("Test 11: Completely Blocking Player PASSED")


print("\nALL WALL TESTS PASSED")