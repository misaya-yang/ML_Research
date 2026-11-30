"""Replay fixed public outputs and repair a single interrupted segment by exact walking.
The custom levels prohibit pushing into adjacency with any equally colored box.
The game accepts at the first winning state and stops at the first invalid move.
"""
from __future__ import annotations

import argparse
import functools
import heapq
import itertools
import json
import random
import re
import time
from collections import Counter, deque
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

BASE = Path(__file__).resolve().parent
DIRECTIONS = 'UDLR'
LETTERS = dict(zip(('UP', 'DOWN', 'LEFT', 'RIGHT'), DIRECTIONS))


def occupied(boxes):
    result = 0
    for group in boxes:
        result |= group
    return result


def members(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


class Board:
    def __init__(self, rows, player, colored_boxes, goals):
        self.stride = len(rows[0]) + 2
        self.delta = (-self.stride, self.stride, -1, 1)
        point = lambda x, y: (y + 1) * self.stride + x + 1
        self.floor = {point(x, y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell != '#'}
        self.neighbors = {pos: [pos + d for d in self.delta if pos + d in self.floor] for pos in self.floor}
        self.adjacent_mask = {pos: sum(1 << n for n in neigh) for pos, neigh in self.neighbors.items()}
        self.goals = tuple(sorted(point(*v) for v in goals))
        self.goal_mask = sum(1 << v for v in self.goals)
        colors = sorted({color for x, y, color in colored_boxes})
        boxes = tuple(sum(1 << point(x, y) for x, y, c in colored_boxes if c == color) for color in colors)
        self.start = (point(*player), boxes)

    def won(self, boxes):
        return occupied(boxes) & ~self.goal_mask == 0

    def push(self, boxes, old, new):
        if new not in self.floor or occupied(boxes) & (1 << new):
            return None
        old_bit, new_bit = 1 << old, 1 << new
        for index, group in enumerate(boxes):
            if group & old_bit:
                other = group ^ old_bit
                if len(boxes) > 1 and self.adjacent_mask[new] & other:
                    return None
                return (*boxes[:index], other | new_bit, *boxes[index + 1:])
        return None

    def step(self, state, direction):
        player, boxes = state
        delta = self.delta[direction]
        new = player + delta
        if new not in self.floor:
            return None
        if not occupied(boxes) & (1 << new):
            return new, boxes
        changed = self.push(boxes, new, new + delta)
        return None if changed is None else (new, changed)

    def walk(self, player, boxes):
        """Return exact shortest zero-push path to every reachable floor cell."""
        obstruction = occupied(boxes)
        reached = {player: ''}
        queue = deque([player])
        while queue:
            pos = queue.popleft()
            for action, delta in zip(DIRECTIONS, self.delta):
                new = pos + delta
                if new not in reached and new in self.floor and not obstruction & (1 << new):
                    reached[new] = reached[pos] + action
                    queue.append(new)
        return reached

    def prefixes(self, tape):
        states = [self.start]
        for action in tape:
            nxt = self.step(states[-1], DIRECTIONS.index(action))
            if nxt is None:
                break
            states.append(nxt)
            if self.won(nxt[1]):
                break
        return states


def read_inputs():
    def xy(value):
        return value['x'], value['y']
    boards = {}
    for p in json.loads((BASE / 'raw/puzzles.json').read_text())['puzzles']:
        rows = [''.join('#' if c == 'wall' else ' ' for c in row) for row in p['terrain']]
        boxes = [(*xy(b), b['color']) for b in p['boxStarts']]
        boards[p['id']] = Board(rows, xy(p['playerStart']), boxes, [xy(g) for g in p['goals']])
    raw = (BASE / 'raw/microbanLevels.ts').read_text().split('`', 2)[1]
    for number, block in enumerate((b for b in re.split(r'^;\s*\d+\s*$', raw, flags=re.M) if b.strip()), 1):
        if number > 10:
            break
        lines = block.strip().splitlines()
        rows = [ln.ljust(max(map(len, lines))) for ln in lines]
        points = [(x,y,c) for y,row in enumerate(rows) for x,c in enumerate(row)]
        player = next((x,y) for x,y,c in points if c in '@+')
        boxes = [(x,y,'orange') for x,y,c in points if c in '$*']
        goals = [(x,y) for x,y,c in points if c in '.*+']
        boards[f'microban-microban-{number}'] = Board(rows, player, boxes, goals)
    logs=[]
    for file in sorted((BASE / 'raw').glob('20*.json')):
        for row in json.loads(file.read_text())['results']:
            tape = ''.join(LETTERS[a] for a in row['moves'])
            board = boards[row['puzzleId']]
            states = board.prefixes(tape)
            solved = board.won(states[-1][1])
            assert (solved, len(states)-1) == (row['solved'],row['stepsExecuted']), (file,row['puzzleName'],solved,len(states)-1,row['stepsExecuted'])
            logs.append((row,tape))
    return boards, logs


class Deadline(Exception):
    pass


class Meter:
    def __init__(self, milliseconds):
        self.start = time.process_time_ns()
        self.limit = self.start + int(milliseconds * 1e6)
        self.work = 0

    def check(self):
        if time.process_time_ns() >= self.limit:
            raise Deadline

    def elapsed(self):
        return (time.process_time_ns() - self.start) / 1e6


def repair(board, tape, meter, single_edit=False):
    """Existential prefix, an arbitrary walk, then an ordered original suffix (any winning endpoint)."""
    states = board.prefixes(tape)
    if not tape:
        return None
    # Failing location first. Each candidate result is independently replayed by the caller.
    choices = list(range(len(states)-1,-1,-1))
    groups = set()
    tail = {}
    actions = [DIRECTIONS.index(a) for a in tape]

    def accept(pos, boxes, j):
        trail = []
        key = pos, boxes, j
        while key not in tail:
            meter.work += 1
            if meter.work % 64 == 0:
                meter.check()
            pos, boxes, j = key
            if board.won(boxes):
                tail[key] = j
                break
            if j == len(actions):
                tail[key] = -1
                break
            nxt = board.step((pos,boxes), actions[j])
            if nxt is None:
                tail[key] = -1
                break
            trail.append(key)
            key = (*nxt,j+1)
        end = tail[key]
        for k in trail:
            tail[k] = end
        return end

    for i in choices:
        meter.check()
        p, boxes = states[i]
        if single_edit:
            for j in range(i,min(len(tape),i+1)+1):
                alternatives = [('',(p,boxes))]
                for d,a in enumerate(DIRECTIONS):
                    nxt = board.step((p,boxes),d)
                    if nxt:
                        alternatives.append((a,nxt))
                for extra,nxt in alternatives:
                    if j-i + len(extra) == 0 or (j-i + len(extra) == 2 and tape[i] == extra):
                        continue
                    end = accept(*nxt,j)
                    if end >= 0:
                        return (tape[:i]+extra+tape[j:end], {'i':i,'j':j,'end':end,'bridge':extra})
        else:
            routes = board.walk(p,boxes)
            component = (min(routes),boxes)
            # Keep successively earlier indices for this push state; once later start positions
            # were exhausted, consider only the newly available tape interval.
            prev_bound = next((idx for key,idx in groups if key == component), len(tape)+1)
            if prev_bound <= i:
                continue
            if prev_bound != len(tape)+1:
                groups.remove((component,prev_bound))
            groups.add((component,i))
            for j in range(i,min(prev_bound,len(tape))):
                for alt, bridge in routes.items():
                    end = accept(alt,boxes,j)
                    if end >= 0:
                        return (tape[:i]+bridge+tape[j:end], {'i':i,'j':j,'end':end,'bridge':bridge})
    return None


def solve(board,tape,meter,use_prefix=False,weight=2):
    """Push-space weighted A* with sound reverse-push distance/assignment and static dead squares."""
    distances={}
    for gi,goal in enumerate(board.goals):
        dist={goal:0}
        q=deque([goal])
        while q:
            point=q.popleft()
            for d in board.delta:
                orig=point-d
                if orig in board.floor and orig-d in board.floor and orig not in dist:
                    dist[orig] = dist[point]+1
                    q.append(orig)
        for pos,value in dist.items():
            distances.setdefault(pos,[10000]*len(board.goals))[gi] = value
    @functools.lru_cache(None)
    def heuristic(mask):
        matrix = np.array([distances.get(p,[10000]*len(board.goals)) for p in members(mask)])
        r,c = linear_sum_assignment(matrix)
        return int(matrix[r,c].sum())
    heap=[]
    seen={}
    ordinal=itertools.count()

    def add(pos,boxes,cost,prefix):
        h=heuristic(occupied(boxes))
        if h>=10000:
            return
        routes=board.walk(pos,boxes)
        key=(min(routes),boxes)
        if seen.get(key,float('inf'))<=cost:
            return
        seen[key]=cost
        heapq.heappush(heap,(weight*h+cost,h,next(ordinal),cost,key,pos,prefix,routes))
    prefixes=board.prefixes(tape) if use_prefix else [board.start]
    for i, state in enumerate(prefixes):
        # Prefix is already available and can be delivered at zero new search depth.
        if i==0 or state[1]!=prefixes[i-1][1]:
            add(*state,0,tape[:i])
    while heap:
        meter.check()
        _,h,_,g,key,pos,plan,routes=heapq.heappop(heap)
        if seen[key]!=g:
            continue
        boxes=key[1]
        if h==0:
            return (plan,{'new_pushes':g})
        meter.work += 1
        for box in members(occupied(boxes)):
            for a,d in zip(DIRECTIONS,board.delta):
                behind=box-d
                if behind not in routes or box+d not in distances:
                    continue
                nxt=board.push(boxes,box,box+d)
                if nxt is not None:
                    add(box,nxt,g+1,plan+routes[behind]+a)
    return None


def run_method(name, board, tape, milliseconds, seed):
    meter=Meter(milliseconds)
    try:
        if name=='repair':
            res=repair(board,tape,meter)
        elif name=='edit1':
            res=repair(board,tape,meter,True)
        elif name=='permuted':
            rng=random.Random(seed)
            seq=list(tape)
            rng.shuffle(seq)
            res=repair(board,''.join(seq),meter)
        elif name=='suffix_shuffled':
            states=board.prefixes(tape)
            split=len(states)-1
            original=tape[:split]
            rng=random.Random(seed)
            suffix=list(tape[split:])
            rng.shuffle(suffix)
            res=repair(board,original+''.join(suffix),meter)
        else:
            res=solve(board,tape,meter,use_prefix=name=='prefix_astar')
        if res:
            assert board.won(board.prefixes(res[0])[-1][1]), (name,res)
            meter.check()
        status='solved' if res else 'exhausted'
    except Deadline:
        res=None
        status='timeout'
    return {'status':status,'ms':round(meter.elapsed(),3),'work':meter.work,'witness':res[0] if res else None,'detail':res[1] if res else None}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--milliseconds',type=float,default=50)
    ap.add_argument('--arms',default='repair,edit1,root_astar,prefix_astar,suffix_shuffled')
    ap.add_argument('--out',required=True)
    args=ap.parse_args()
    boards,logs=read_inputs()
    out=[]
    for i,(row,tape) in enumerate(logs):
        item={k:row[k] for k in ['puzzleId','puzzleName','modelId','solved','stepsExecuted','inputTokens','outputTokens','reasoningTokens','inferenceTimeMs']}
        item['tape_length']=len(tape)
        item['arms']={}
        if not row['solved']:
            arms=args.arms.split(',')
            random.Random(20261126+i).shuffle(arms)
            for arm in arms:
                item['arms'][arm] = run_method(arm,boards[row['puzzleId']],tape,args.milliseconds,20261126+i)
        out.append(item)
    result={'timeout_ms':args.milliseconds,'arms':args.arms.split(','),'archive_rows':len(out),'data':out}
    Path(args.out).write_text(json.dumps(result,indent=2)+'\n')
    print('archive direct',sum(r['solved'] for r in out),len(out))
    for arm in result['arms']:
        print(arm,Counter(r['arms'][arm]['status'] for r in out if not r['solved']))
        if arm=='repair':
            print([(r['modelId'],r['puzzleName']) for r in out if not r['solved'] and r['arms'][arm]['status']=='solved'])


if __name__=='__main__':
    main()
