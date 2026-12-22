import argparse,csv,random,os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from game_state import GameState
from ai import choose,Search
from time import perf_counter
MATCHES=[('Easy','Medium'),('Easy','Hard'),('Medium','Hard'),('Greedy','Hard')]
def play(job):
    a,b,i,seed,limit=job
    rng=random.Random(seed+i); g=GameState(); sides=(a,b) if i%2==0 else (b,a)
    depths=[]; times=[]
    for ply in range(200):
        level=sides[g.current_player-1]
        result=choose(g,level,rng,time_limit=limit)
        if level=='Hard': depths.append(result.depth); times.append(result.elapsed)
        assert g.apply_action(result.action), result
        if g.winner: break
    return dict(match=f'{a} vs {b}',game=i+1,seed=seed+i,p1=sides[0],p2=sides[1],winner=sides[g.winner-1] if g.winner else 'Draw',plies=ply+1,hard_moves=len(depths),hard_depth_sum=sum(depths),hard_max_seconds=max(times,default=0),hard_over_limit=sum(t>limit for t in times),time_limit=limit)
def pruning(out):
    rng=random.Random(472); g=GameState(); rows=[]
    for i in range(20):
        if g.winner: g=GameState()
        for _ in range(2):
            if g.winner: g=GameState()
            g.apply_action(choose(g,'Easy',rng).action)
        plain=Search(); start=perf_counter(); v,a=plain.root(g,3,False); t1=perf_counter()-start
        ab=Search(); start=perf_counter(); w,b=ab.root(g,3,True); t2=perf_counter()-start
        assert v==w,(i,v,w)
        rows.append(dict(position=i+1,depth=3,plain_nodes=plain.nodes,ab_nodes=ab.nodes,plain_seconds=t1,ab_seconds=t2,score=v))
    with open(out/'pruning.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--games',type=int,default=50);p.add_argument('--workers',type=int,default=min(4,os.cpu_count() or 1));p.add_argument('--time-limit',type=float,default=2.0);p.add_argument('--output',default='results');args=p.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True); pruning(out)
    jobs=[(a,b,i,47200+1000*j,args.time_limit) for j,(a,b) in enumerate(MATCHES) for i in range(args.games)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool, open(out/'games.csv','w',newline='') as f:
        writer=None
        for i,row in enumerate(pool.map(play,jobs)):
            if writer is None: writer=csv.DictWriter(f,fieldnames=row);writer.writeheader()
            writer.writerow(row);f.flush()
            if (i+1)%10==0: print(f'{i+1}/{len(jobs)} games',flush=True)
if __name__=='__main__': main()
