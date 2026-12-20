# ==========================================
# 1. CONSTANTS
# ==========================================

BOARD_SIZE = 9
WALL_SIZE = BOARD_SIZE - 1

EMPTY = 0
PLAYER_1 = 1
PLAYER_2 = 2

HORIZONTAL = 1
VERTICAL = 2

DIRECTIONS = {
    "N": (-1,  0),
    "S": ( 1,  0),
    "E": ( 0,  1),
    "W": ( 0, -1)
}


# ==========================================
# 2. CHECK BOARD BOUNDARIES
# ==========================================

def is_inside_board(r, c):

    return (
        0 <= r < BOARD_SIZE and
        0 <= c < BOARD_SIZE
    )


# ==========================================
# 3. CHECK WALL ARRAY BOUNDARIES
# ==========================================

def is_valid_wall_index(r, c):

    return (
        0 <= r < WALL_SIZE and
        0 <= c < WALL_SIZE
    )


# ==========================================
# 4. CHECK WALL EXISTENCE
# ==========================================

def has_wall(walls, r, c, orientation):

    if not is_valid_wall_index(r, c):
        return False

    return walls[r][c] == orientation


# ==========================================
# 5. CHECK IF MOVEMENT IS BLOCKED
# ==========================================

def is_blocked(walls, r, c, direction):

    if direction == "N":

        return (
            has_wall(walls, r-1, c-1, HORIZONTAL)
            or
            has_wall(walls, r-1, c, HORIZONTAL)
        )

    elif direction == "S":

        return (
            has_wall(walls, r, c-1, HORIZONTAL)
            or
            has_wall(walls, r, c, HORIZONTAL)
        )

    elif direction == "E":

        return (
            has_wall(walls, r-1, c, VERTICAL)
            or
            has_wall(walls, r, c, VERTICAL)
        )

    elif direction == "W":

        return (
            has_wall(walls, r-1, c-1, VERTICAL)
            or
            has_wall(walls, r, c-1, VERTICAL)
        )

    else:
        raise ValueError("Invalid direction")


# ==========================================
# 6. GET VALID JUMP MOVEMENTS
# ==========================================

def get_jump_moves(board, walls, position, direction):

    jump_moves = []

    r, c = position
    dr, dc = DIRECTIONS[direction]

    # Calculate opponent position
    opp_r = r + dr
    opp_c = c + dc

    # Check opponent position boundaries
    if not is_inside_board(opp_r, opp_c):
        return jump_moves

    # Check wall between player and opponent
    if is_blocked(walls, r, c, direction):
        return jump_moves

    # Check that an opponent actually exists
    if board[opp_r][opp_c] == EMPTY:
        return jump_moves

    if board[opp_r][opp_c] == board[r][c]:
        return jump_moves

    # --------------------------------------
    # Case 1: Straight jump
    # --------------------------------------

    jump_r = opp_r + dr
    jump_c = opp_c + dc

    if (is_inside_board(jump_r, jump_c)
            and not is_blocked(
                walls, opp_r, opp_c, direction
            )):

        if board[jump_r][jump_c] == EMPTY:
            jump_moves.append((jump_r, jump_c))

        return jump_moves

    # --------------------------------------
    # Case 2: Diagonal jump
    # --------------------------------------

    # Straight jump blocked by wall or edge

    if direction in ("N", "S"):
        diagonal_directions = ("E", "W")

    else:
        diagonal_directions = ("N", "S")

    for side in diagonal_directions:

        side_dr, side_dc = DIRECTIONS[side]

        diag_r = opp_r + side_dr
        diag_c = opp_c + side_dc

        # Check boundaries
        if not is_inside_board(diag_r, diag_c):
            continue

        # Check wall beside opponent
        if is_blocked(walls, opp_r, opp_c, side):
            continue

        # Check destination availability
        if board[diag_r][diag_c] == EMPTY:
            jump_moves.append((diag_r, diag_c))

    return jump_moves


# ==========================================
# 7. GET ALL VALID MOVEMENTS
# ==========================================

def get_valid_moves(board, walls, position):

    valid_moves = []

    r, c = position

    if not is_inside_board(r, c):
        return valid_moves

    if board[r][c] == EMPTY:
        return valid_moves

    # Iterate over North, South, East, West

    for direction, (dr, dc) in DIRECTIONS.items():

        new_r = r + dr
        new_c = c + dc

        # Step 1: Check board boundaries

        if not is_inside_board(new_r, new_c):
            continue

        # Step 2: Check blocking walls

        if is_blocked(walls, r, c, direction):
            continue

        # Step 3: Normal movement

        if board[new_r][new_c] == EMPTY:

            valid_moves.append((new_r, new_c))

        # Step 4: Opponent encountered

        elif board[new_r][new_c] != board[r][c]:

            jump_moves = get_jump_moves(
                board,
                walls,
                position,
                direction
            )

            valid_moves.extend(jump_moves)

    return valid_moves


# ==========================================
# 8. EXECUTE PAWN MOVEMENT
# ========================================== //remove 8

def move_pawn(board, walls, position, destination): 

    valid_moves = get_valid_moves(
        board,
        walls,
        position
    )

    # Reject illegal movement

    if destination not in valid_moves:
        return False

    old_r, old_c = position
    new_r, new_c = destination

    # Move player to new position

    board[new_r][new_c] = board[old_r][old_c]

    # Clear previous position

    board[old_r][old_c] = EMPTY

    return True