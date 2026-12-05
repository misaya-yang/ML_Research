"""Standalone payload-preserving native C Mendo control (CPU only build).

Same projected-word equality, lane order and SplitMix64 as vector Mendo. C
emits only assignments of *original* proposals to lanes, not hit positions
or an interner's representative. Each such positional origin enters at most
one lane. Equal accepted words can retain distinct original patch payloads.

The ordinary metered FIFO owns all raw/physical/invalid/prefetch accounting.
Example for a separately scoped future rollout, with a ProjectedMark Oracle:

    with build_marked_mendo() as kernel:
        marks = kernel.run(FastFIFO(oracle, Stop), M, seed)

Use at most 128 warmed valid marks per dispatch, and the existing after-take
and outer post-sync deadline guards. Never adapt the frozen unmarked runner
in place. No retained historical tape or historical word-id map: extra state
is O(M + dispatch), separate from the FIFO's current paid prefetch. Ordinary
floating-point/PRNG and censoring caveats apply; CPU parity is not GPU speed.
"""
import ctypes as C
from contextlib import contextmanager
from operator import index
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


MAX_VALID_DISPATCH = 128
MAX_LANES = 65536
_U64_MAX = (1 << 64) - 1
_UNSET = object()
_SRC = Path(__file__).with_name("marked_mendo_scan.c")


class _Event(C.Structure):
    _fields_ = [("lane", C.c_size_t), ("offset", C.c_size_t)]


def _encode_window(window, lane_marks, lane_ids):
    """IDs need remain stable only for candidates which the C state retains.

    Temporaries for the rest of this warmed window can be reused next
    dispatch. An equality key never determines which original payload wins.
    """
    table = {}
    used_ids = set()
    for mark, word_id in zip(lane_marks, lane_ids):
        if word_id:
            if table.setdefault(mark, word_id) != word_id:
                raise AssertionError("incompatible equality IDs in live lanes")
            used_ids.add(word_id)
    nxt = 1
    encoded = []
    for mark in window:
        v = table.get(mark, 0)
        if not v:
            while nxt in used_ids:
                nxt += 1
            v = table[mark] = nxt
            used_ids.add(nxt)
            nxt += 1
        encoded.append(v)
    return encoded


class MarkedMendo:
    def __init__(self, so_path):
        lib = self._lib = C.CDLL(str(Path(so_path).resolve(strict=True)))
        self._create = lib.marked_mendo_new
        self._create.argtypes = (C.c_size_t, C.c_uint64, C.c_uint64)
        self._create.restype = C.c_void_p
        self._take = lib.marked_mendo_take
        self._take.argtypes = (C.c_void_p, C.POINTER(C.c_uint32), C.c_size_t,
                               C.POINTER(_Event), C.POINTER(C.c_size_t))
        self._take.restype = C.c_size_t
        self._done = lib.marked_mendo_done
        self._done.argtypes = (C.c_void_p,)
        self._done.restype = C.c_int
        self._free = lib.marked_mendo_free
        self._free.argtypes = (C.c_void_p,)
        self._free.restype = None

    def run(self, fifo, m, seed, *, max_valid_dispatch=MAX_VALID_DISPATCH):
        """Run exact independent lanes over an existing metered warmed FIFO.

        fifo.ready() exposes only paid, warmed valid marks; fifo.labels and
        fifo.k are the current buffer and cursor; fifo._take(n) advances the
        ledger and performs its post-consumption time guard. fifo.cap is its
        physical request cap. The only payload operations are holding and
        returning the exact original Python mark objects.
        """
        m, seed, limit = index(m), index(seed), index(max_valid_dispatch)
        cap = index(fifo.cap)
        if not 1 <= m <= MAX_LANES or not 1 <= limit <= MAX_VALID_DISPATCH:
            raise ValueError("require 1..65536 lanes and 1..128 valid marks per dispatch")
        if not 0 < cap < _U64_MAX or not 0 <= seed <= _U64_MAX:
            raise ValueError("invalid physical cap or 64-bit SplitMix seed")
        lane_marks = [_UNSET]*m
        lane_ids = [0]*m
        ev = (_Event*limit)()
        ne = C.c_size_t(0)
        state = self._create(m, seed, cap)
        if not state:
            raise RuntimeError("unable to allocate marked Mendo lanes")
        try:
            while True:
                n = min(index(fifo.ready()), limit)
                start = index(fifo.k)
                if n <= 0 or start < 0:
                    raise RuntimeError("invalid warmed valid FIFO shape")
                # The slice is already prepaid. Looking at equality keys to
                # intern unused suffix entries does not influence the gate.
                warm = fifo.labels[start:start+n]
                if len(warm) != n:
                    raise RuntimeError("short warmed valid FIFO slice")
                ids = _encode_window(warm, lane_marks, lane_ids)
                words = (C.c_uint32*n)(*ids)
                used = self._take(state, words, n, ev, C.byref(ne))
                if not 1 <= used <= n or ne.value > used:
                    raise RuntimeError("invalid marked dispatch consumption ledger")
                old = -1
                for j in range(ne.value):
                    lane, at = ev[j].lane, ev[j].offset
                    if lane >= m or not old < at < used:
                        raise RuntimeError("invalid marked candidate provenance")
                    lane_marks[lane] = warm[at]
                    lane_ids[lane] = ids[at]
                    old = at
                # No returned result, even when the last lane accepted, can
                # bypass the original physical/raw/wall accounting guard.
                fifo._take(used)
                if self._done(state):
                    if any(v is _UNSET for v in lane_marks):
                        raise RuntimeError("complete marked group has an unset lane")
                    return lane_marks
        finally:
            self._free(state)


@contextmanager
def build_marked_mendo(cc="cc"):
    """Compile into a temporary directory with the existing system compiler."""
    compiler = shutil.which(cc)
    if compiler is None:
        raise RuntimeError(f"marked Mendo compiler not found: {cc}")
    with TemporaryDirectory(prefix="marked-mendo-") as temporary:
        out = Path(temporary) / "marked_mendo.so"
        subprocess.run([compiler, "-O3", "-std=c11", "-shared", "-fPIC",
                        str(_SRC), "-o", str(out), "-lm"],
                       check=True, capture_output=True, text=True, timeout=60)
        yield MarkedMendo(out)
