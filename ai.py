from functools import lru_cache
from time import perf_counter
from math import inf
from game_state import MOVE, WALL

WIN = 10000

class Deadline(Exception):
    pass

@lru_cache(maxsize=16)
def geometry(n):
    edges=[]
    for r in range(n):
        for c in range(n):
            row=[]
            for dr,dc in ((-1,0),(1,0),(0,-1),(0,1)):
                rr,cc=r+dr,c+dc
                if not (0<=rr<n and 0<=cc<n): row.append((-1,0,0));continue
                if dr:
                    anchors=[(min(r,rr),x) for x in (c-1,c)]
                else:
                    anchors=[(x,min(c,cc)) for x in (r-1,r)]
                bits=sum(1<<(a*(n-1)+b) for a,b in anchors if 0<=a<n-1 and 0<=b<n-1)
                row.append((rr*n+cc,bits if dr else 0,bits if dc else 0))
            edges.append(tuple(row))
    wall_data=[]
    for r in range(n-1):
        for c in range(n-1):
            bit=1<<(r*(n-1)+c)
            hc=bit | (bit>>1 if c else 0) | (bit<<1 if c<n-2 else 0)
            vc=bit | (bit>>(n-1) if r else 0) | (bit<<(n-1) if r<n-2 else 0)
            down=3<<(r*n+c); east=(1<<(r*n+c)) | (1<<((r+1)*n+c))
            wall_data.append((hc,vc,down,east))
    full=(1<<(n*n))-1; left=sum(1<<(r*n) for r in range(n)); top=(1<<n)-1
    return tuple(edges),tuple(wall_data),full,left,left<<(n-1),top

def bits(mask):
    while mask:
        bit=mask & -mask
        yield bit.bit_length()-1
        mask^=bit

@lru_cache(maxsize=60000)
def layout(n,h,v):
    _,data,full,left,right,top=geometry(n)
    down=east=0
    for i in bits(h): down|=data[i][2]
    for i in bits(v): east|=data[i][3]
    def bfs(front):
        layers=[]; seen=0
        while front:
            layers.append(front); seen|=front
            front=(((front&~down)<<n)|((front&~(down<<n))>>n)|((front&~(east|right))<<1)|((front&~((east<<1)|left))>>1))&full&~seen
        return tuple(layers)
    return bfs(top<<(n*(n-1))),bfs(top)

def dist(layers,p):
    bit=1<<p
    for d,l in enumerate(layers):
        if l&bit:return d
    return inf

def snapshot(g):
    n=g.size; h=v=0
    for r,row in enumerate(g.walls):
        for c,o in enumerate(row):
            if o==1:h|=1<<(r*(n-1)+c)
            elif o==2:v|=1<<(r*(n-1)+c)
    return (g.player1_pos[0]*n+g.player1_pos[1],g.player2_pos[0]*n+g.player2_pos[1],h,v,g.player1_walls,g.player2_walls,g.current_player-1)

def pawn_moves(n,s,player):
    p,q=s[player],s[1-player]; h,v=s[2:4]; edges=geometry(n)[0]
    out=[]
    for i,(dest,hm,vm) in enumerate(edges[p]):
        if dest<0 or h&hm or v&vm:continue
        if dest!=q:out.append(dest);continue
        land,hm,vm=edges[q][i]
        if land>=0 and not(h&hm or v&vm):out.append(land);continue
        for j in ((2,3) if i<2 else (0,1)):
            land,hm,vm=edges[q][j]
            if land>=0 and not(h&hm or v&vm):out.append(land)
    return out

def terminal(n,s):
    if s[0]//n==n-1:return 0
    if s[1]//n==0:return 1
    return None

def apply(s,action):
    p,q,h,v,w1,w2,t=s
    kind,index=action
    if kind==0:
        if t==0:p=index
        else:q=index
    else:
        if kind==1:h|=1<<index
        else:v|=1<<index
        if t==0:w1-=1
        else:w2-=1
    return (p,q,h,v,w1,w2,1-t)

def external(n,a):
    kind,i=a
    return (MOVE,*divmod(i,n)) if kind==0 else (WALL,*divmod(i,n-1),kind)

def path_masks(n,s,player,layers):
    p=s[player]; d=dist(layers,p); h,v=s[2:4]; edges=geometry(n)[0]; hm=vm=0
    while d>0 and d!=inf:
        for q,a,b in edges[p]:
            if q>=0 and not(h&a or v&b) and layers[d-1]&(1<<q):
                hm|=a;vm|=b;p=q;d-=1;break
        else:break
    return hm,vm

class HardSearch:
    def __init__(self,n,deadline,wall_weight=5.0,wall_limit=3,node_limit=2600):
        self.n=n;self.deadline=deadline;self.wall_weight=wall_weight;self.wall_limit=wall_limit;self.node_limit=node_limit
        self.nodes=0;self.tt={};self.orders={};self.evals={};self.hits=0
    def check(self):
        if self.nodes>=self.node_limit or perf_counter()>=self.deadline:raise Deadline()
    def evaluate(self,s):
        if s in self.evals:return self.evals[s]
        n=self.n; win=terminal(n,s)
        if win is not None:return WIN if win==0 else -WIN
        layers=layout(n,s[2],s[3]);d=[dist(layers[i],s[i]) for i in (0,1)]
        t=s[6]; moves=pawn_moves(n,s,t)
        if moves:
            d[t]=min(d[t]+1,1+min(dist(layers[t],p) for p in moves))
        value=10*(d[1]-d[0])+self.wall_weight*(s[4]-s[5])+(0.5 if t==0 else -0.5)
        self.evals[s]=value
        return value
    def actions(self,s):
        if s in self.orders:return self.orders[s]
        n=self.n;t=s[6];sign=1 if t==0 else -1
        moves=[(sign*self.evaluate(apply(s,(0,p))),(0,p)) for p in pawn_moves(n,s,t)]
        walls=[]
        if s[4+t]:
            h,v=s[2:4]; layers=layout(n,h,v); data=geometry(n)[1]
            hm,vm=path_masks(n,s,1-t,layers[1-t])
            for kind,mask in ((1,hm),(2,vm)):
                for i in bits(mask):
                    self.check();bit=1<<i;hc,vc,_,_=data[i]
                    if (kind==1 and (h&hc or v&bit)) or (kind==2 and (v&vc or h&bit)):continue
                    a=(kind,i);ns=apply(s,a);l=layout(n,ns[2],ns[3]);d1=dist(l[0],s[0]);d2=dist(l[1],s[1])
                    if d1==inf or d2==inf:continue
                    score=sign*self.evaluate(ns)
                    r,c=divmod(i,n-1);pr,pc=divmod(s[1-t],n)
                    proximity=abs(r+.5-pr)+abs(c+.5-pc)
                    walls.append((score,-proximity,a))
        walls.sort(reverse=True)
        actions=tuple(a for _,a in sorted(moves+[(x,a) for x,_,a in walls[:self.wall_limit]],reverse=True))
        self.orders[s]=actions;return actions
    def search(self,s,depth,alpha,beta,prune=True,use_tt=True):
        self.check();self.nodes+=1
        win=terminal(self.n,s)
        if win is not None:return ((WIN+depth) if win==0 else (-WIN-depth)),None
        if depth==0:return self.evaluate(s),None
        key=(s,depth); original_alpha,original_beta=alpha,beta
        entry=self.tt.get(key) if use_tt else None
        if entry:
            val,flag,a=entry;self.hits+=1
            if flag=='exact':return val,a
            if flag=='lower':alpha=max(alpha,val)
            else:beta=min(beta,val)
            if prune and alpha>=beta:return val,a
        actions=self.actions(s)
        prior=self.tt.get((s,depth-1)) if use_tt else None
        if prior and prior[2] in actions:
            a=prior[2]; actions=(a,)+tuple(x for x in actions if x!=a)
        maximizing=s[6]==0;best=-inf if maximizing else inf;action=actions[0]
        for a in actions:
            val,_=self.search(apply(s,a),depth-1,alpha,beta,prune,use_tt)
            if (maximizing and val>best) or (not maximizing and val<best):best,action=val,a
            if maximizing:alpha=max(alpha,best)
            else:beta=min(beta,best)
            if prune and alpha>=beta:break
        if use_tt:
            flag='upper' if best<=original_alpha else 'lower' if best>=original_beta else 'exact'
            self.tt[key]=(best,flag,action)
        return best,action

def choose_hard(g,time_limit=2.,max_depth=7,wall_weight=5.0,wall_limit=3,node_limit=2600):
    start=perf_counter();s=snapshot(g);n=g.size
    fallback=(MOVE,*g.get_valid_moves()[0]);action=fallback;completed=0;score=0.
    search=HardSearch(n,start+max(0,time_limit-min(.15,time_limit*.15)),wall_weight,wall_limit,node_limit)
    for depth in range(1,max_depth+1):
        try:val,a=search.search(s,depth,-inf,inf)
        except Deadline:break
        action=external(n,a);completed=depth;score=val if s[6]==0 else -val
        if abs(val)>=WIN:break
    return action,completed,search.nodes,perf_counter()-start,score
