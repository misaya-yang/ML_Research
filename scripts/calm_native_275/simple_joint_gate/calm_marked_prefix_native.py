"""Paid CALM local word-escort rollouts with original raw patch transitions.

The supplied provider has Native's `patch`, `back`, `clock()`, `reset(seed)`,
and `advance(padded_ids)`. It must share its clock with back and expose a
fresh IID raw batch/word-projection stream after each reset+advance. The
caller tokenizes *only the initial prompt*: a route advances by its exact
accepted 4-token patch (including the original suffix and padding).

The uncapped target is the alpha=1.5 power of each state-local **valid,
closed first-word** distribution, lifted by the original conditional raw
patch distribution. It is not the exact power of full patches or strings.
Use of finite RNG floats has the same scope as the existing native arms.
Under the global budget the whole ordered group completes or abstains;
completion-conditioned output is not claimed exact. No GPU allocation,
backend creation, warmup, or file/log writes occur here.
"""
from collections import Counter
from dataclasses import asdict, dataclass, field
from math import isfinite
from operator import index
from pathlib import Path
from random import Random
from typing import Optional
import sys


HERE = Path(__file__).resolve().parent
QUALITY = HERE.parents[3] / "Claude_worksapce/A_STAR_Long/calm_quality"
if str(QUALITY) not in sys.path:
    sys.path.insert(0, str(QUALITY))
if __package__:
    from ..calm_native_exact_groups import vector_mendo
    from .native_simple import FROZEN_B, FROZEN_L, simple_prefix
    from .projected_patch_lift import ProjectedPatchBackend, lift
else:
    if str(HERE.parent) not in sys.path:
        sys.path.insert(0, str(HERE.parent))
    from calm_native_exact_groups import vector_mendo
    from native_simple import FROZEN_B, FROZEN_L, simple_prefix
    from projected_patch_lift import ProjectedPatchBackend, lift
from protocol import MICRO, canonical, seed, sha
from samplers import Oracle, Stop


ARMS = ("simple_prefix", "vector_mendo")
ALPHA = 1.5
PROTOCOL = "calm-local-word-escort-original-mark-v1"
CUTOFFS = frozenset(("draw_cutoff", "wall_cutoff"))
PATCH = 4


@dataclass(frozen=True)
class BucketReceipt:
    depth: int
    routes: int
    sampler: str
    remaining_raw: int
    aligned_cap: int
    prefilled: bool
    prefill_s: float
    complete: bool
    cutoff: object
    physical: int
    logical: int
    valid: int
    valid_physical: int
    bursts: int

    def public(self):
        return dict(asdict(self),
                    invalid_physical=self.physical-self.valid_physical,
                    unused_physical=self.physical-self.logical)


@dataclass(frozen=True)
class RolloutReceipt:
    arm: str
    routes: int
    horizon: int
    max_raw: int
    max_seconds: float
    microbatch: int
    prefetch: int
    simple_L: float
    simple_packet_cap: int
    simple_tickets_per_route: int
    min_share_routes: int
    share_depth_limit: Optional[int]
    eos_absorbing: bool
    root_payload_sha: Optional[str]
    root_elapsed_s: Optional[float]
    termination: str
    elapsed_s: float
    plans: tuple
    buckets: tuple
    # Private mark payloads are produced for in-memory downstream use only.
    outputs: object = field(repr=False)

    @property
    def complete(self):
        return self.termination == "complete"

    @property
    def physical(self):
        return sum(x.physical for x in self.buckets)

    @property
    def logical(self):
        return sum(x.logical for x in self.buckets)

    @property
    def valid(self):
        return sum(x.valid for x in self.buckets)

    def public(self):
        """Numeric experiment receipt, without prefix/outputs or text."""
        valid_physical = sum(x.valid_physical for x in self.buckets)
        return dict(protocol=PROTOCOL, alpha=ALPHA, arm=self.arm,
                    routes=self.routes, horizon=self.horizon,
                    eos_absorbing=self.eos_absorbing,
                    max_raw=self.max_raw, max_seconds=self.max_seconds,
                    microbatch=self.microbatch, prefetch=self.prefetch,
                    simple_L=self.simple_L, simple_packet_cap=self.simple_packet_cap,
                    simple_tickets_per_route=self.simple_tickets_per_route,
                    min_share_routes=self.min_share_routes,
                    share_depth_limit=self.share_depth_limit,
                    root_completed=self.root_payload_sha is not None,
                    root_payload_sha=self.root_payload_sha,
                    root_elapsed_s=self.root_elapsed_s,
                    complete=self.complete, termination=self.termination,
                    elapsed_s=self.elapsed_s,
                    rmst_s=min(self.elapsed_s,self.max_seconds) if self.complete else self.max_seconds,
                    physical=self.physical, logical=self.logical, valid=self.valid,
                    valid_physical=valid_physical,
                    invalid_physical=self.physical-valid_physical,
                    unused_physical=self.physical-self.logical,
                    bursts=sum(x.bursts for x in self.buckets),
                    prefills=sum(x.prefilled for x in self.buckets),
                    prefill_s=sum(x.prefill_s for x in self.buckets),
                    planned_bucket_sizes=[list(x) for x in self.plans],
                    continuation_lengths=dict(Counter(map(len,self.outputs))) if self.complete else None,
                    buckets=[b.public() for b in self.buckets])


def rollout_native(provider, start_ids, m, horizon, *, pair_seed, arm,
                   max_raw, max_seconds, prefetch=MICRO, microbatch=MICRO,
                   eos_token_id=None, simple_L=FROZEN_L,
                   simple_packet_cap=FROZEN_B, simple_tickets_per_route=32,
                   min_share_routes=1, share_depth_limit=None, sampler=None, independent_sampler=None):
    """Return an ordered in-memory patch group and a redacted rollout receipt.

    One paid Oracle, one reset and one prefill per occupied full-token-prefix
    bucket at each depth, with routes serviced in original index order.
    Raw initialization is keyed by (paired seed, depth, full padded prefix),
    not arm, order, or bucket size. Thus the two arms see the same raw tape
    prefix whenever they reach the same state. All bursts, invalid patches,
    and unread buffered physical rows are billed to this one global budget.
    A final remainder smaller than a native microbatch is unspendable.

    Read-only sampler injection is for mock tests. For the simple arm, an
    optional min_share_routes uses vector Mendo on smaller buckets; this is
    solely a group-size policy, never a sample-dependent or cutoff fallback.
    Packet size uses only the declared group size and fixed parameters.
    share_depth_limit=1 shares only the root and otherwise preserves the same
    full-prefix grouping, prefill schedule, and independent sampler. None shares
    at every depth. Exact uncapped laws are identical for these policies.
    The existing Python vector Mendo keeps original proposal objects.
    independent_sampler may supply the separately checked marked C control;
    it then serves both the independent arm and all small-bucket fallbacks.
    Do not substitute a native scanner that interns marks by word alone.

    If eos_token_id is set, an already *valid and accepted* patch containing
    EOS ends its route after that entire patch; it is not truncated or decoded.
    EOS-only/no-closed-word patches remain subject to the common invalid filter.
    All stopped groups return no partial outputs and no fallback.
    """
    m, horizon, pair_seed = index(m), index(horizon), index(pair_seed)
    max_raw, microbatch, prefetch = index(max_raw), index(microbatch), index(prefetch)
    simple_packet_cap = index(simple_packet_cap)
    simple_tickets_per_route = index(simple_tickets_per_route)
    min_share_routes = index(min_share_routes)
    if share_depth_limit is not None:
        share_depth_limit = index(share_depth_limit)
        if share_depth_limit < 0:
            raise ValueError("share depth limit must be nonnegative")
    prefix = tuple(index(token) for token in start_ids)
    if getattr(provider, "patch", None) != PATCH or not prefix or len(prefix)%PATCH or min(prefix)<0:
        raise ValueError("expected a nonempty padded CALM token prefix of complete four-token patches")
    if m < 1 or horizon < 0 or max_raw < 0:
        raise ValueError("expected positive group size, nonnegative horizon and physical cap")
    if not isfinite(max_seconds) or max_seconds <= 0:
        raise ValueError("expected a finite positive wall cap")
    if microbatch < MICRO or microbatch%MICRO or prefetch < microbatch or prefetch%microbatch:
        raise ValueError("prefetch must be a positive multiple of the backend and Oracle microbatch")
    if not isfinite(simple_L) or simple_L <= 0 or min(simple_packet_cap,simple_tickets_per_route,min_share_routes)<1:
        raise ValueError("invalid frozen group-size policy")
    if arm not in ARMS:
        raise ValueError("choose a marked-proposal-preserving native arm")
    if sampler is not None and not callable(sampler):
        raise TypeError("sampler injection must be callable")
    if eos_token_id is not None:
        eos_token_id = index(eos_token_id)
        if eos_token_id < 0:
            raise ValueError("invalid EOS id")

    clock = provider.clock
    started = clock()
    total = 0
    root_payload_sha = root_elapsed_s = None
    plans, ledger = [], []
    states, suffixes, active = [prefix]*m, [[] for _ in range(m)], [True]*m

    def tick():
        if clock()-started > max_seconds:
            raise Stop("wall_cutoff")

    def receipt(why):
        outputs = tuple(tuple(s) for s in suffixes) if why=="complete" else None
        measured = clock()-started
        if why=="complete" and measured>max_seconds:
            why,outputs = "wall_cutoff",None
        return RolloutReceipt(arm,m,horizon,max_raw,max_seconds,microbatch,prefetch,
                              simple_L,simple_packet_cap,simple_tickets_per_route,
                              min_share_routes,share_depth_limit,eos_token_id is not None,
                              root_payload_sha,root_elapsed_s,why,
                              measured,tuple(plans),tuple(ledger),outputs)

    try:
        for depth in range(horizon):
            tick()
            groups = {}
            for route,state in enumerate(states):
                if active[route]:
                    groups.setdefault(state,[]).append(route)
            if not groups:
                break
            plans.append(tuple(len(routes) for routes in groups.values()))
            for state,routes in groups.items():
                n = len(routes)
                share = (arm=="simple_prefix" and n>=min_share_routes and
                         (share_depth_limit is None or depth<share_depth_limit))
                method = "injected" if sampler is not None else (
                    "simple_prefix" if share else "vector_mendo")
                if method == "vector_mendo" and independent_sampler is not None:
                    method = "vector_mendo_marked_c"
                remaining = max_raw-total
                cap = remaining - remaining%microbatch
                oracle = None
                prefilled = complete = False
                prefill_s = 0.
                cutoff = None
                try:
                    tick()
                    if cap < microbatch:
                        raise Stop("draw_cutoff")
                    prefill_start = clock()
                    try:
                        provider.reset(seed(PROTOCOL,"raw",pair_seed,depth,state))
                        tick()
                        provider.advance(state)
                        prefilled = True
                    finally:
                        prefill_s = clock()-prefill_start
                    tick()
                    backend = ProjectedPatchBackend(provider.back)
                    oracle = Oracle(backend,"word",prefetch,started,cap=cap,stop=max_seconds)
                    rng = Random(seed(PROTOCOL,"policy",pair_seed,depth,state,arm))
                    if sampler is not None:
                        select = sampler
                    elif method in ("vector_mendo", "vector_mendo_marked_c"):
                        select = vector_mendo if independent_sampler is None else independent_sampler
                    else:
                        packet = min(simple_packet_cap, simple_tickets_per_route*n)
                        def select(o,r,count):
                            return simple_prefix(o,r,count,L=simple_L,B=packet)
                    chosen = lift(oracle,select,rng,n)
                    if any(mark.scope is not backend.scope for mark in chosen):
                        raise RuntimeError("sampler returned a proposal from the wrong prefix stream")
                    tick()
                    for route,mark in zip(routes,chosen):
                        patch = tuple(index(x) for x in mark.patch)
                        states[route] = state + patch
                        suffixes[route].append(patch)
                        if eos_token_id is not None and eos_token_id in patch:
                            active[route] = False
                    if depth == 0:
                        digest = sha(canonical([PROTOCOL,pair_seed,[s[0] for s in suffixes]]))
                        took = clock()-started
                        if took>max_seconds:
                            raise Stop("wall_cutoff")
                        root_payload_sha,root_elapsed_s = digest,took
                    complete = True
                except Stop as exc:
                    cutoff = str(exc)
                    if cutoff not in CUTOFFS:
                        raise RuntimeError("unexpected native stop status") from exc
                    raise
                finally:
                    billed = oracle.physical if oracle is not None else 0
                    logical = oracle.raw if oracle is not None else 0
                    valid = oracle.valid if oracle is not None else 0
                    valid_generated = oracle.valid_generated if oracle is not None else 0
                    bursts = oracle.bursts if oracle is not None else 0
                    if not (0<=valid<=logical<=billed<=cap and valid<=valid_generated<=billed
                            and billed%microbatch==0):
                        raise RuntimeError("invalid global physical/native FIFO charge")
                    total += billed
                    ledger.append(BucketReceipt(depth,n,method,remaining,cap,prefilled,prefill_s,
                                                complete,cutoff,billed,logical,valid,valid_generated,bursts))
        tick()
    except Stop as exc:
        if str(exc) not in CUTOFFS:
            raise
        return receipt(str(exc))
    return receipt("complete")


def paired_rollouts(provider, start_ids, m, horizon, *, pair_seed, order=None, **options):
    """Run both arms without sharing partial model/oracle caches across arms."""
    if order is None:
        order = list(ARMS)
        Random(seed(PROTOCOL,"arm-order",index(pair_seed))).shuffle(order)
    if len(order)!=2 or set(order)!=set(ARMS):
        raise ValueError("paired comparison must include each marked arm exactly once")
    # Freeze initial input before reuse, including when caller passes a generator.
    start_ids = tuple(start_ids)
    return {arm:rollout_native(provider,start_ids,m,horizon,pair_seed=pair_seed,arm=arm,**options)
            for arm in order}
