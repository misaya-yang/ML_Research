"""Stronger domain-specific ordinary controls and tape-conditional backward goal extraction."""
from __future__ import annotations
import argparse, functools, heapq, itertools, json, random
from collections import Counter,deque
from pathlib import Path
from repair_replay import BASE, Board, Deadline, DIRECTIONS, Meter, members, occupied, read_inputs


def goal_assignments(board):
    sizes=[g.bit_count() for g in board.start[1]]
    forbid_adjacent = len(sizes)>1 and all(not board.adjacent_mask[p]&g for g in board.start[1] for p in members(g))
    def split(available,sizes):
        if not sizes:
            yield ()
            return
        for cells in itertools.combinations(members(available),sizes[0]):
            mask=sum(1<<c for c in cells)
            if forbid_adjacent and any(board.adjacent_mask[c]&mask for c in cells):
                continue
            for rest in split(available^mask,sizes[1:]):
                yield (mask,*rest)
    return tuple(split(board.goal_mask,sizes))


def search(board,tape,meter,seed_prefix, use_hint, helper=0, seed=20261126, retarget=False):
    target=goal_assignments(board)
    if not target: return None
    floor=board.floor
    delta=board.delta
    distances={}
    for goal in board.goals:
        dist={goal:0}
        q=deque([goal])
        while q:
            p=q.popleft()
            for d in delta:
                n=p-d
                if n in floor and n-d in floor and n not in dist:
                    dist[n]=dist[p]+1
                    q.append(n)
        distances[goal]=dist
    live=set().union(*(v.keys() for v in distances.values()))
    @functools.lru_cache(None)
    def match(mask,goals):
        if not mask: return 0
        low=mask & -mask
        p=low.bit_length()-1
        return min((distances[g].get(p,10000)+match(mask^low,goals^(1<<g)) for g in members(goals)),default=10000)
    @functools.lru_cache(None)
    def h(boxes):
        return min(sum(match(b,t) for b,t in zip(boxes,assigned)) for assigned in target)

    # Every entry certifies a continuation by replay; the goal color allocation and initial
    # color invariant are shared with both classical controls.
    anchors={}
    if use_hint and tape:
        # Finite backward slices for a prespecified end-of-response window. All anchored
        # suffixes end at the original final action. Work cap is shared with the planner.
        rng=random.Random(seed)
        stop_index=len(board.prefixes(tape))-1
        rev_tape=list(tape[stop_index:][-32:])
        if helper == 1: rng.shuffle(rev_tape)
        max_anchor_us=min(12_000,(meter.limit-meter.start)//1000//5)
        stop_at=meter.start+max_anchor_us*1000
        frontier=[(p,B) for B in target for p in sorted(floor) if not occupied(B)&(1<<p)]
        for i in range(len(rev_tape)-1,-1,-1):
            if not frontier or __import__('time').process_time_ns()>=stop_at: break
            d=delta[DIRECTIONS.index(rev_tape[i])]
            nxt=set()
            for p,boxes in frontier:
                before=p-d
                if before not in floor or occupied(boxes)&(1<<before): continue
                nxt.add((before,boxes))
                ahead=p+d
                if ahead not in floor:continue
                for ci,b in enumerate(boxes):
                    if b&(1<<ahead):
                        old_group=b^(1<<ahead)
                        if len(boxes)>1 and (board.adjacent_mask[ahead]&old_group or board.adjacent_mask[p]&old_group): break
                        prior=(*boxes[:ci],old_group|(1<<p),*boxes[ci+1:])
                        if p in live:
                            nxt.add((before,prior))
                        break
            frontier=sorted(nxt)
            for p,B in frontier:
                if not board.won(B):
                    anchors.setdefault(B,{}).setdefault(p,''.join(rev_tape[i:]))
    if helper == 2:
        # Ordinary backward push-space BFS. Each reverse transition stores an exact
        # forward push plus the walk to its parent's certified continuation.
        deadline = meter.start + min(12_000_000, (meter.limit-meter.start)//5)
        goal_queue=deque()
        visited=set()
        for B in target:
            remaining=set(floor)-set(members(occupied(B)))
            while remaining:
                pos=min(remaining)
                routes=board.walk(pos,B)
                remaining.difference_update(routes)
                key=(min(routes),B)
                visited.add(key)
                goal_queue.append((pos,B,'',routes))
        while goal_queue and __import__('time').process_time_ns()<deadline:
            pos,B,tail,routes=goal_queue.popleft()
            block=occupied(B)
            for q in members(block):
                for a,d in zip(DIRECTIONS,delta):
                    old=q-d
                    stand=old-d
                    if old not in routes or stand not in floor or block&(1<<stand) or old not in live: continue
                    prev=board.push(B,q,old)
                    if prev is None:continue
                    here=board.walk(stand,prev)
                    key=(min(here),prev)
                    if key in visited: continue
                    visited.add(key)
                    back=routes[old].translate(str.maketrans('UDLR','DURL'))[::-1]
                    witness=a+back+tail
                    anchors.setdefault(prev,{}).setdefault(stand,witness)
                    goal_queue.append((stand,prev,witness,here))
    prefixes=board.prefixes(tape) if seed_prefix else [board.start]
    target_boxes=None
    if retarget == 'bridge' and anchors:
        # An exact bridge is attempted only if all but at most one same-color box
        # already coincide. Every other box stays fixed. No suffix may be consumed
        # until its exact initial player component and colored layout are reached.
        relevant={B:ends for B,ends in anchors.items() if h(B)>=2}
        deadline=meter.start+(meter.limit-meter.start)//4
        prior_layouts=set()
        for i in range(len(prefixes)-1,-1,-1):
            if __import__('time').process_time_ns() >= deadline:break
            p,P=prefixes[i];routes=board.walk(p,P);key=(min(routes),P)
            if key in prior_layouts:continue
            prior_layouts.add(key)
            if P in relevant:
                for via,word in relevant[P].items():
                    if via in routes:
                        return tape[:i]+routes[via]+word,dict(new_pushes=0,backward_suffix=len(word),anchor_box_states=len(anchors),exact_bridge=True)
            alterations={}
            for B in relevant:
                diff=[(ci,g^t) for ci,(g,t) in enumerate(zip(P,B)) if g!=t]
                if len(diff)!=1 or diff[0][1].bit_count()!=2:continue
                ci=diff[0][0];old=(P[ci]&~B[ci]).bit_length()-1
                alterations.setdefault((ci,old),{})[B]=relevant[B]
            for (color,old),end_positions in alterations.items():
                if __import__('time').process_time_ns()>=deadline:break
                queue=deque([(old,P,'',routes,0)]);visited={(old,min(routes))}
                while queue and __import__('time').process_time_ns()<deadline:
                    movable,boxes,path,walking,n_pushes=queue.popleft();meter.work+=1
                    if boxes in end_positions:
                        for via,word in end_positions[boxes].items():
                            if via in walking:
                                return tape[:i]+path+walking[via]+word,dict(new_pushes=n_pushes,backward_suffix=len(word),anchor_box_states=len(anchors),exact_bridge=True)
                    for action,d in zip(DIRECTIONS,delta):
                        behind=movable-d
                        if behind not in walking or movable+d not in live:continue
                        nxt=board.push(boxes,movable,movable+d)
                        if nxt is None:continue
                        after_routes=board.walk(movable,nxt)
                        key=movable+d,min(after_routes)
                        if key not in visited:
                            visited.add(key);queue.append((movable+d,nxt,path+walking[behind]+action,after_routes,n_pushes+1))
    if retarget is True and anchors:
        # A retained suffix makes its certified entry an equally valid terminal for
        # the *remaining* search. Compare distance to that entry with distance to the
        # original goal at each available paid seed. Choose one before forward search.
        candidates=[B for B in anchors if h(B)>=2]
        layout_seeds={B for _,B in prefixes}
        # The shortest-to-terminal metric must be calculated for the new targets,
        # preserving box colors. Build per-target one-box reverse distances lazily.
        def add_dist(goal):
            if goal in distances: return
            dist={goal:0};q=deque([goal])
            while q:
                p=q.popleft()
                for d in delta:
                    n=p-d
                    if n in floor and n-d in floor and n not in dist:
                        dist[n]=dist[p]+1
                        q.append(n)
            distances[goal]=dist
        best=None
        for B in candidates:
            meter.check()
            for q in members(occupied(B)):add_dist(q)
            merit=max(h(P)-sum(match(p,t) for p,t in zip(P,B)) for P in layout_seeds)
            rank=(merit,h(B))
            if merit>0 and (best is None or rank>best):
                target_boxes=B;best=rank
    @functools.lru_cache(None)
    def search_h(B):
        initial=h(B)
        if target_boxes is None:return initial
        alt=sum(match(b,t) for b,t in zip(B,target_boxes))
        return min(initial,alt)
    heap=[]; sequence=itertools.count();seen={}
    @functools.lru_cache(None)
    def component(pos,boxes):
        paths=board.walk(pos,boxes)
        return min(paths),paths
    def add(pos,boxes,g,plan):
        hb=h(boxes)
        if hb>=10000: return
        rep,routes=component(pos,boxes)
        key=(rep,boxes)
        if seen.get(key,100000)<=g: return
        seen[key]=g
        ordering=search_h(boxes)
        heapq.heappush(heap,(2*ordering+g,hb,next(sequence),g,key,pos,plan,routes))
    prefixes=board.prefixes(tape) if seed_prefix else [board.start]
    for i,(p,B) in enumerate(prefixes):
        if i==0 or prefixes[i-1][1]!=B:
            add(p,B,0,tape[:i]);meter.check()
    while heap:
        meter.check()
        _,hb,_,g,key,p,plan,routes=heapq.heappop(heap)
        if seen[key]!=g:continue
        B=key[1]
        if hb==0: return plan,dict(new_pushes=g,backward_suffix=0,anchor_box_states=len(anchors))
        if B in anchors:
            for via,tail in anchors[B].items():
                if via in routes: return plan+routes[via]+tail,dict(new_pushes=g,backward_suffix=len(tail),anchor_box_states=len(anchors))
        meter.work+=1
        for box in members(occupied(B)):
            for a,d in zip(DIRECTIONS,delta):
                behind=box-d
                if behind not in routes or box+d not in live:continue
                out=board.push(B,box,box+d)
                if out is not None: add(box,out,g+1,plan+routes[behind]+a)
    return None


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ms',type=int,default=50);ap.add_argument('--out',required=True);ap.add_argument('--repeat',type=int,default=1);ap.add_argument('--arms',default='colour_root,colour_prefix,suffix_anchor,shuffle_anchor');args=ap.parse_args()
    boards,rows=read_inputs();out=[]
    for idx,(r,tape) in enumerate(rows):
        if r['solved']:continue
        item={'board':r['puzzleName'],'model':r['modelId'],'results':{}}
        for trial in range(args.repeat):
            arms=args.arms.split(',');random.Random(20261126+idx+trial).shuffle(arms)
            for arm in arms:
                b=boards[r['puzzleId']];meter=Meter(args.ms);res=None
                try:
                    res=search(b,tape,meter,arm!='colour_root',arm in ('suffix_anchor','shuffle_anchor','targeted_tail','targeted_shuffle','bridge_tail','bridge_shuffle'),(2 if arm in ('reverse_bfs','targeted_reverse','bridge_reverse') else int(arm in ('shuffle_anchor','targeted_shuffle','bridge_shuffle'))),20261126+idx,('bridge' if arm.startswith('bridge') else arm.startswith('targeted')))
                    if res:
                        assert b.won(b.prefixes(res[0])[-1][1]),(arm,idx,res)
                        meter.check()
                    status='solved' if res else 'exhausted'
                except Deadline:res=None;status='timeout'
                item['results'].setdefault(arm,[]).append(dict(status=status,ms=round(meter.elapsed(),3),expanded=meter.work,witness=res[0] if res else None,detail=res[1] if res else None))
        out.append(item)
    Path(args.out).write_text(json.dumps(dict(ms=args.ms,rows=out),indent=2)+'\n')
    for arm in args.arms.split(','):
        print(arm,Counter(r['results'][arm][0]['status'] for r in out))
    for r in out:
        if 'suffix_anchor' in r['results'] and r['results']['suffix_anchor'][0]['status']=='solved' and r['results']['suffix_anchor'][0]['detail']['backward_suffix']:
            print(r['model'],r['board'],[(k,v[0]['status'],v[0]['ms']) for k,v in r['results'].items()],r['results']['suffix_anchor'][0]['detail'])

if __name__=='__main__':main()
