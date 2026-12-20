from collections import deque
from movement import DIRECTIONS, is_inside_board, is_blocked


# ==========================================
# 1. BFS SHORTEST PATH
# ==========================================

def shortest_path(walls, start_pos, goal_row):

    # Queue contains (row, column, distance)
    queue = deque()

    # Store visited positions
    visited = set()

    start_r, start_c = start_pos

    # Initialize BFS
    queue.append((start_r, start_c, 0))
    visited.add((start_r, start_c))

    while queue:

        r, c, distance = queue.popleft()

        # Check if goal reached
        if r == goal_row:
            return distance

        # Explore all four directions
        for direction, (dr, dc) in DIRECTIONS.items():

            new_r = r + dr
            new_c = c + dc

            # Check boundaries
            if not is_inside_board(new_r, new_c):
                continue

            # Check visited cells
            if (new_r, new_c) in visited:
                continue

            # Check blocking walls
            if is_blocked(walls, r, c, direction):
                continue

            # Mark as visited
            visited.add((new_r, new_c))

            # Add to queue
            queue.append((new_r, new_c, distance + 1))

    # No available path
    return float("inf")