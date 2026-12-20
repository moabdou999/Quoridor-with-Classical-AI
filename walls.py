from movement import (
    EMPTY,
    HORIZONTAL,
    VERTICAL,
    BOARD_SIZE,
    WALL_SIZE,
    has_wall,
    is_valid_wall_index
)

from pathfinding import shortest_path


# ==========================================
# 1. CHECK OVERLAPPING WALLS
# ==========================================

def is_overlapping(walls, r, c, orientation):

    # Horizontal wall
    # Check left and right neighbors

    if orientation == HORIZONTAL:

        return (
            has_wall(walls, r, c-1, HORIZONTAL)
            or
            has_wall(walls, r, c+1, HORIZONTAL)
        )

    # Vertical wall
    # Check upper and lower neighbors

    elif orientation == VERTICAL:

        return (
            has_wall(walls, r-1, c, VERTICAL)
            or
            has_wall(walls, r+1, c, VERTICAL)
        )

    else:
        raise ValueError("Invalid wall orientation")

# ==========================================
# 2. CHECK WALL GEOMETRY
# ==========================================

def is_valid_wall_geometry(walls, r, c, orientation):

    # Check boundaries
    if not is_valid_wall_index(r, c):
        return False

    # Check orientation
    if orientation not in (HORIZONTAL, VERTICAL):
        return False

    # Check occupied center
    # Prevent crossing and identical placement
    if walls[r][c] != EMPTY:
        return False

    # Check overlapping
    if is_overlapping(walls, r, c, orientation):
        return False

    return True
# ==========================================
# 3. CHECK COMPLETE WALL VALIDITY
# ==========================================

def is_valid_wall_placement(
        walls,
        r,
        c,
        orientation,
        remaining_walls,
        player1_pos,
        player2_pos):

    # Check remaining walls
    if remaining_walls <= 0:
        return False

    # Check geometry
    if not is_valid_wall_geometry(
            walls, r, c, orientation):

        return False

    # Temporarily place wall
    walls[r][c] = orientation

    try:

        # Check Player 1 path
        distance_1 = shortest_path(
            walls,
            player1_pos,
            BOARD_SIZE - 1
        )

        if distance_1 == float("inf"):
            return False

        # Check Player 2 path
        distance_2 = shortest_path(
            walls,
            player2_pos,
            0
        )

        if distance_2 == float("inf"):
            return False

        return True

    finally:

        # Always remove temporary wall
        walls[r][c] = EMPTY

# ==========================================
# 4. GET ALL VALID WALL PLACEMENTS
# ==========================================

def get_valid_walls(
        walls,
        remaining_walls,
        player1_pos,
        player2_pos):

    valid_walls = []

    # No remaining walls
    if remaining_walls <= 0:
        return valid_walls

    # Iterate over all wall centers
    for r in range(WALL_SIZE):

        for c in range(WALL_SIZE):

            # Check both orientations
            for orientation in (HORIZONTAL, VERTICAL):

                if is_valid_wall_placement(
                        walls,
                        r,
                        c,
                        orientation,
                        remaining_walls,
                        player1_pos,
                        player2_pos):

                    valid_walls.append(
                        (r, c, orientation)
                    )

    return valid_walls
# ==========================================
# 5. PLACE WALL
# ========================================== //remove 5 and 6

def place_wall(
        walls,
        r,
        c,
        orientation,
        remaining_walls,
        player1_pos,
        player2_pos):

    # Validate wall
    if not is_valid_wall_placement(
            walls,
            r,
            c,
            orientation,
            remaining_walls,
            player1_pos,
            player2_pos):

        return False, remaining_walls

    # Permanently place wall
    walls[r][c] = orientation

    # Decrement remaining walls
    remaining_walls -= 1

    return True, remaining_walls
# ==========================================
# 6. UNDO WALL PLACEMENT
# ==========================================

def undo_wall(walls, r, c, remaining_walls):

    if not is_valid_wall_index(r, c):
        raise ValueError("Invalid wall index")

    if walls[r][c] == EMPTY:
        raise ValueError("No wall to remove")

    # Remove wall
    walls[r][c] = EMPTY

    # Restore wall count
    remaining_walls += 1

    return remaining_walls