from functools import lru_cache

@lru_cache(maxsize=64)
def boundary_masks(n):
    all_cells = (1 << (n*n))-1
    left = sum(1 << (r*n) for r in range(n))
    return all_cells, left, left << (n-1)

@lru_cache(maxsize=24000)
def distance_layers(layout):
    n = len(layout)+1
    all_cells, left, right = boundary_masks(n)
    down = east = 0
    for r, row in enumerate(layout):
        for c, wall in enumerate(row):
            if wall == 1:
                down |= 3 << (r*n+c)
            elif wall == 2:
                east |= ((1 << (r*n+c)) | (1 << ((r+1)*n+c)))
    def bfs(front):
        seen = front
        layers = [front]
        while front:
            front = (((front & ~down) << n) | ((front & ~(down << n)) >> n) |
                     ((front & ~(east | right)) << 1) | ((front & ~((east << 1) | left)) >> 1)) & all_cells & ~seen
            if front:
                layers.append(front)
                seen |= front
        return tuple(layers)
    top = (1 << n)-1
    return bfs(top << (n*(n-1))), bfs(top)

def layout_key(walls):
    return tuple(map(tuple, walls))

def distance(layers, pos, n):
    bit = 1 << (pos[0]*n+pos[1])
    for d, layer in enumerate(layers):
        if layer & bit:
            return d
    return float('inf')

def shortest_path(walls, start_pos, goal_row):
    n = len(walls)+1
    return distance(distance_layers(layout_key(walls))[int(goal_row == 0)], start_pos, n)

def distances(game):
    a,b = distance_layers(layout_key(game.walls))
    return distance(a, game.player1_pos, game.size), distance(b, game.player2_pos, game.size)
