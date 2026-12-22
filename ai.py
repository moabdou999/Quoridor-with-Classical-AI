from dataclasses import dataclass
from time import perf_counter
import random
from game_state import MOVE, WALL
from movement import DIRECTIONS, is_blocked, HORIZONTAL, VERTICAL
from walls import is_valid_wall_geometry
from pathfinding import distances, distance_layers, layout_key, distance

@dataclass(frozen=True)
class Weights:
    path: float = 10.0
    walls: float = 2.5
    mobility: float = 0.5

@dataclass
class SearchResult:
    action: tuple
    depth: int = 0
    nodes: int = 0
    elapsed: float = 0.0
    score: float = 0.0

class SearchTimeout(Exception):
    pass

def evaluate(g, player, weights=Weights()):
    if g.winner:
        return 10000 if g.winner == player else -10000
    d1,d2 = distances(g)
    def mobility(pos):
        r,c = pos
        return sum(0 <= r+dr < g.size and 0 <= c+dc < g.size and not is_blocked(g.walls,r,c,k)
                   for k,(dr,dc) in DIRECTIONS.items())
    value = weights.path*(d2-d1)+weights.walls*(g.player1_walls-g.player2_walls)
    if weights.mobility:
        value += weights.mobility*(mobility(g.player1_pos)-mobility(g.player2_pos))
    return value if player == 1 else -value

def path_wall_candidates(g, player):
    """Walls intersecting one shortest route of the opponent; no wall is forced."""
    n = g.size
    pos = g.player1_pos if player == 1 else g.player2_pos
    layers = distance_layers(layout_key(g.walls))[player-1]
    d = distance(layers,pos,n)
    candidates = set()
    while d > 0:
        r,c = pos
        for k,(dr,dc) in DIRECTIONS.items():
            q = (r+dr,c+dc)
            if not (0 <= q[0] < n and 0 <= q[1] < n) or is_blocked(g.walls,r,c,k):
                continue
            if not (layers[d-1] & (1 << (q[0]*n+q[1]))):
                continue
            if dr:
                candidates.update((min(r,q[0]), x, HORIZONTAL) for x in (c-1,c))
            else:
                candidates.update((x,min(c,q[1]),VERTICAL) for x in (r-1,r))
            pos=q; d-=1; break
        else:
            break
    return sorted(candidates)

def ordered_actions(g, weights=Weights(), wall_limit=2, check=lambda: None):
    player = g.current_player
    moves=[]; walls=[]
    for r,c in g.get_valid_moves():
        a=(MOVE,r,c); g._apply_legal_action(a)
        try: moves.append((evaluate(g,player,weights),a))
        finally: g.undo_action()
    if g.remaining_walls:
        for r,c,o in path_wall_candidates(g,3-player):
            check()
            if not is_valid_wall_geometry(g.walls,r,c,o): continue
            g.walls[r][c]=o
            try:
                d1,d2=distances(g)
                valid = d1 != float('inf') and d2 != float('inf')
                if valid:
                    score=evaluate(g,player,weights)-weights.walls
                    walls.append((score,(WALL,r,c,o)))
            finally: g.walls[r][c]=0
    walls.sort(reverse=True)
    return sorted(moves+walls[:wall_limit],reverse=True)

class Search:
    def __init__(self, weights=Weights(), wall_limit=2, deadline=float('inf')):
        self.weights=weights; self.wall_limit=wall_limit; self.deadline=deadline; self.nodes=0
    def check(self):
        if perf_counter() >= self.deadline: raise SearchTimeout()
    def tree(self,g,depth,root,alpha,beta,prune):
        self.check(); self.nodes+=1
        if depth==0 or g.winner:
            v=evaluate(g,root,self.weights)
            return v + (depth if v>9000 else -depth if v<-9000 else 0)
        maximizing=g.current_player==root
        best=-float('inf') if maximizing else float('inf')
        for _,a in ordered_actions(g,self.weights,self.wall_limit,self.check):
            g._apply_legal_action(a)
            try: val=self.tree(g,depth-1,root,alpha,beta,prune)
            finally: g.undo_action()
            if maximizing:
                best=max(best,val); alpha=max(alpha,best)
            else:
                best=min(best,val); beta=min(beta,best)
            if prune and alpha>=beta: break
        return best
    def root(self,g,depth,prune,preferred=None,rng=None):
        self.check(); self.nodes+=1
        player=g.current_player; actions=ordered_actions(g,self.weights,self.wall_limit,self.check)
        if rng: 
            rng.shuffle(actions); actions.sort(key=lambda x:x[0],reverse=True)
        if preferred: actions.sort(key=lambda x:x[1]!=preferred)
        best=-float('inf'); action=actions[0][1]
        for _,a in actions:
            g._apply_legal_action(a)
            try: val=self.tree(g,depth-1,player,best if prune else -float('inf'),float('inf'),prune)
            finally: g.undo_action()
            if val>best: best,action=val,a
        return best,action

def choose(g, level, rng=None, time_limit=2.0, max_depth=7, weights=Weights()):
    """Return legal action; hard uses a 150 ms safety margin and completed depths."""
    start=perf_counter(); rng=rng or random.Random()
    if g.winner: raise ValueError('Game already over')
    moves=[(MOVE,r,c) for r,c in g.get_valid_moves()]
    if level.lower() in ('easy','random'):
        a=rng.choice(g.get_legal_actions()); return SearchResult(a,elapsed=perf_counter()-start)
    if level.lower()=='greedy':
        player=g.current_player; ranked=[]
        for a in moves:
            g._apply_legal_action(a)
            try: d=distances(g)[player-1]; ranked.append((d,a))
            finally: g.undo_action()
        best=min(d for d,a in ranked); a=rng.choice([a for d,a in ranked if d==best]); return SearchResult(a,elapsed=perf_counter()-start)
    if level.lower()=='medium':
        search=Search(weights); score,a=search.root(g,3,False,rng=rng)
        return SearchResult(a,3,search.nodes,perf_counter()-start,score)
    if level.lower()=='hard':
        from hard_ai import choose_hard
        return SearchResult(*choose_hard(g,time_limit,max_depth))
    if level.lower()!='legacy_hard': raise ValueError('Unknown AI level')
    max_depth=min(max_depth,5)
    search=Search(weights,deadline=start+max(0,time_limit-min(.15,time_limit*.15)))
    result=SearchResult(moves[0]); preferred=None
    for depth in range(1,max_depth+1):
        try: score,a=search.root(g,depth,True,preferred,rng)
        except SearchTimeout: break
        result.action=a; result.depth=depth; result.score=score; preferred=a
        if abs(score)>=10000: break
    result.nodes=search.nodes; result.elapsed=perf_counter()-start
    return result
