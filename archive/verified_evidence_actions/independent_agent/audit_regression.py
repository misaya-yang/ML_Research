"""Exact tail contracts starting at the first unexecuted action in the frozen archive.
Classify nontriviality by a sound lower bound on pushes still required. Each
recorded extremal witness is replayed from its specifically regressed state.
"""
import functools,itertools,json,random
from collections import Counter,deque
from colour_control import goal_assignments
from repair_replay import BASE,DIRECTIONS,members,occupied,read_inputs


def sampler(board,start_filter=False):
    target=goal_assignments(board);delta=board.delta;floor=board.floor
    goal_dist={}
    for goal in board.goals:
        dist={goal:0};q=deque([goal]);
        while q:
            p=q.popleft()
            for d in delta:
                n=p-d
                if n in floor and n-d in floor and n not in dist:
                    dist[n]=dist[p]+1;q.append(n)
        goal_dist[goal]=dist
    @functools.lru_cache(None)
    def mc(b,goals):
        if not b:return 0
        low=b&-b;p=low.bit_length()-1
        return min(goal_dist[g].get(p,10000)+mc(b^low,goals^(1<<g)) for g in members(goals))
    @functools.lru_cache(None)
    def h(boxes):return min(sum(mc(b,g) for b,g in zip(boxes,T)) for T in target)
    # Necessary origin compatibility, ignoring blocking boxes and player connectivity.
    from_initial={}
    for q0 in members(occupied(board.start[1])):
        can={q0};q=deque([q0])
        while q:
            u=q.popleft()
            for d in delta:
                nxt=u+d
                if u-d in floor and nxt in floor and nxt not in can:can.add(nxt);q.append(nxt)
        from_initial[q0]=can
    @functools.lru_cache(None)
    def has_assignment(src,tgt):
        if not src:return True
        low=src&-src;q=low.bit_length()-1
        return any(t in from_initial[q] and has_assignment(src^low,tgt^(1<<t)) for t in members(tgt))
    @functools.lru_cache(None)
    def filter_layout(B):
        return all(has_assignment(start,want) for start,want in zip(board.start[1],B))
    terminal={(p,B) for B in target for p in floor if not occupied(B)&(1<<p)}
    def sample(tape,limit=100000):
        front=terminal;best=None;work=0;depth=0;greatest=0;seen=set()
        for i in range(len(tape)-1,-1,-1):
            if not front or work + len(front)>limit:break
            d=delta[DIRECTIONS.index(tape[i])];nf=set();work+=len(front)
            for p,B in front:
                before=p-d
                if before not in floor or occupied(B)&(1<<before):continue
                nf.add((before,B));ahead=p+d
                if ahead not in floor:continue
                for idx,g in enumerate(B):
                    if g&(1<<ahead):
                        other=g^(1<<ahead)
                        if len(B)>1 and ((board.adjacent_mask[ahead]|board.adjacent_mask[p])&other):break
                        old=(*B[:idx],other|(1<<p),*B[idx+1:]);nf.add((before,old));break
            front=nf;depth+=1
            for p,B in sorted(front):
                lb=h(B)
                if lb>0 and lb<10000 and (not start_filter or filter_layout(B)):
                    seen.add((p,B))
                    if lb>greatest:
                        greatest=lb;best=(p,B,i)
        if best:
            p,B,i=best; s=(p,B); trace=tape[i:]
            for a in trace:
                s=board.step(s,DIRECTIONS.index(a)); assert s is not None
            assert board.won(s[1]);best=dict(player=p,boxes=B,tail=trace)
        return dict(max_push_lower_bound=greatest,max_checked_depth=depth,reachable_contracts=len(seen),transitions=work,max_example=best)
    return sample


if __name__=='__main__':
    boards,logs=read_inputs();fns={k:sampler(b) for k,b in boards.items()};out=[]
    for i,(r,w) in enumerate(logs):
        if r['solved']:continue
        tail=w[r['stepsExecuted']:][-32:];shuffle=list(tail);random.Random(20261126+i).shuffle(shuffle)
        out.append(dict(model=r['modelId'],board=r['puzzleName'],unexecuted=len(w)-r['stepsExecuted'],real=fns[r['puzzleId']](tail),shuffled=fns[r['puzzleId']](''.join(shuffle))))
    (BASE/'receipts/regression_census.json').write_text(json.dumps(out,indent=2)+'\n')
    for a in ['real','shuffled']:
        print(a,Counter(r[a]['max_push_lower_bound'] for r in out));print('boards',[(k,len({r['board'] for r in out if r[a]['max_push_lower_bound']>=k})) for k in [1,2,3,4,6]])
    print('differences',Counter((r['real']['max_push_lower_bound']>r['shuffled']['max_push_lower_bound']) - (r['real']['max_push_lower_bound']<r['shuffled']['max_push_lower_bound']) for r in out))
