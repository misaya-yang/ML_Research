# Adapted from results/local_runs/native-firstpass-1qr7b1va/check_mbpp.py SHA-256 355d155df12048ea490f72b7dc5ac29338d9dbe0704d64e1344beb513758c77e; the weekend protocol gives each sandboxed assertion ten seconds.
"""Run trusted public MBPP assertions against restricted, untrusted Python on macOS.

check(code, setup, tests) returns one {"status": ..., "detail": ...} per test.
Call smoke_test() on the actual Mac before scoring. A non-passing smoke test
is an infrastructure failure. MBPP_PYTHON may name a trusted absolute Python.
"""
import ctypes
import functools
import json
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_WORKER = r'''
import ast, builtins, collections, functools, itertools, math, re, resource
import bisect, heapq, json, operator, statistics, sys, types, typing

def reply(status, detail=""):
    print(json.dumps({"status": status, "detail": detail[:150]}), flush=True)

def cap(key, n):
    which = getattr(resource, key, None)
    if which is not None:
        _, hard = resource.getrlimit(which)
        n = n if hard == resource.RLIM_INFINITY else min(hard, n)
        resource.setrlimit(which, (n, n))

resource.setrlimit(resource.RLIMIT_CPU, (9, 10))
cap("RLIMIT_FSIZE", 0)
cap("RLIMIT_CORE", 0)
cap("RLIMIT_NOFILE", 32)
try:
    cap("RLIMIT_DATA", 384 * 1024**2)
except ValueError:
    # This Darwin kernel rejects finite DATA limits. The supervising process
    # independently enforces the existing RSS threshold for every worker.
    if sys.platform != "darwin":
        raise

class Unsupported(Exception):
    pass

exports = {
    "math": [n for n in dir(math) if not n.startswith("_")],
    "itertools": "accumulate chain combinations combinations_with_replacement compress count cycle dropwhile filterfalse groupby islice pairwise permutations product repeat starmap takewhile tee zip_longest".split(),
    "functools": "cache lru_cache reduce".split(),
    "collections": "Counter defaultdict deque OrderedDict".split(),
    "heapq": "heapify heappop heappush heappushpop heapreplace merge nlargest nsmallest".split(),
    "bisect": "bisect bisect_left bisect_right insort insort_left insort_right".split(),
    "statistics": "mean fmean median median_low median_high mode multimode stdev variance pstdev pvariance".split(),
    "operator": "add sub mul truediv floordiv mod neg eq ne lt le gt ge xor and_ or_ itemgetter".split(),
    "re": "compile escape findall finditer fullmatch match search split sub subn A ASCII I IGNORECASE M MULTILINE S DOTALL X VERBOSE".split(),
    "typing": "Any Callable Dict FrozenSet Iterable Iterator List Mapping Optional Sequence Set Tuple Union".split(),
}
modules = {n: types.SimpleNamespace(**{k: getattr(sys.modules[n], k) for k in keys if hasattr(sys.modules[n], k)}) for n, keys in exports.items()}
methods = set("""
abs add append appendleft bit_count bit_length capitalize casefold center clear conjugate copy
count decode difference difference_update discard elements encode endswith expandtabs extend
extendleft find format_float_positional fromkeys get group groups groupdict hexdigest hex index
insert intersection intersection_update is_integer isalnum isalpha isascii isdecimal isdigit
isdisjoint isidentifier islower isnumeric isprintable isspace issubset issuperset istitle isupper
items join keys ljust lower lstrip maketrans most_common move_to_end partition pop popitem
popleft remove removeprefix removesuffix replace reverse rfind rindex rjust rpartition rsplit
rstrip rotate search setdefault sort span split splitlines startswith strip sub subtract
swapcase symmetric_difference symmetric_difference_update title total translate union update upper
values zfill start end match findall fullmatch finditer real imag numerator denominator
""".split())
attrs = methods | {k for keys in exports.values() for k in keys}
safe_names = """
abs all any ascii bin bool bytes chr dict divmod enumerate filter float format frozenset hash hex
int isinstance issubclass iter len list map max min next oct ord pow range repr reversed round
set slice sorted str sum tuple zip ArithmeticError AssertionError Exception IndexError KeyError
LookupError RuntimeError StopIteration TypeError ValueError ZeroDivisionError
""".split()
safe = {k: getattr(builtins, k) for k in safe_names}
def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in modules or any(k not in exports[name] for k in (fromlist or ())):
        raise Unsupported("import outside supported subset")
    return modules[name]
safe["__import__"] = safe_import

def validate(tree):
    defs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.ClassDef, ast.AsyncFunctionDef, ast.Await, ast.AsyncFor, ast.AsyncWith, ast.Global, ast.Nonlocal, ast.Match)):
            raise Unsupported(type(n).__name__)
        if isinstance(n, ast.Attribute) and (n.attr not in attrs or not isinstance(n.ctx, ast.Load)):
            raise Unsupported("attribute " + n.attr[:45])
        if isinstance(n, ast.FormattedValue) and n.conversion not in (-1, 97, 114, 115):
            raise Unsupported("format conversion")
        if isinstance(n, ast.Name) and (n.id.startswith("__") and n.id != "__name__" or n.id in ("open","eval","exec","globals","locals","vars","getattr","setattr","delattr","dir","input","print","breakpoint","help","compile","type","object","super","memoryview","exit","quit")):
            raise Unsupported("name " + n.id[:45])
        if isinstance(n, ast.FunctionDef) and n.name.startswith("__"):
            raise Unsupported("special function")
        if isinstance(n, ast.alias) and (n.name.startswith("_") or n.asname and n.asname.startswith("_")):
            raise Unsupported("private import alias")
        if isinstance(n, ast.Import) and any(a.name not in modules for a in n.names):
            raise Unsupported("import outside supported subset")
        if isinstance(n, ast.ImportFrom) and (n.level or n.module not in modules or any(a.name not in exports[n.module] for a in n.names)):
            raise Unsupported("import outside supported subset")
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}

def worker():
    code, setup, test = json.load(sys.stdin)
    try:
        tree = ast.parse(code, filename="<candidate>")
        if sum(1 for _ in ast.walk(tree)) > 8000:
            raise Unsupported("oversized syntax tree")
        names = validate(tree)
        program = compile(tree, "<candidate>", "exec", dont_inherit=True)
    except SyntaxError as exc:
        return reply("fail", "SyntaxError at candidate line " + str(exc.lineno))
    except (ValueError, RecursionError):
        return reply("unsupported", "invalid or oversized source")
    except Unsupported as exc:
        return reply("unsupported", str(exc))
    # Compile/setup benchmark text separately. Invalid harness input is never a wrong answer.
    try:
        trusted = {"__builtins__": builtins.__dict__}
        exec(compile(setup, "<trusted-setup>", "exec", dont_inherit=True), trusted)
        test_tree = ast.parse(test, filename="<trusted-test>")
        if not any(isinstance(node, ast.Assert) for node in test_tree.body):
            return reply("infra_error", "expected a top-level MBPP assertion")
        assertion = compile(test_tree, "<trusted-test>", "exec", dont_inherit=True, optimize=0)
    except BaseException as exc:
        return reply("infra_error", "benchmark setup: " + type(exc).__name__)
    private = {"__builtins__": safe, "__name__": "candidate"}
    try:
        exec(program, private)
        # Only requested API names, never candidate globals or shadowed test builtins.
        for name in names.intersection(assertion.co_names):
            if name not in trusted and not hasattr(builtins, name):
                value = private.get(name)
                if not isinstance(value, types.FunctionType):
                    raise Unsupported("non-function entry point")
                trusted[name] = value
        exec(assertion, trusted)
    except Unsupported as exc:
        return reply("unsupported", str(exc))
    except MemoryError:
        return reply("resource_limit", "memory")
    except BaseException as exc:
        tb, line = exc.__traceback__, None
        while tb:
            if tb.tb_frame.f_code.co_filename == "<candidate>":
                line = tb.tb_lineno
            tb = tb.tb_next
        detail = type(exc).__name__ + ((" at candidate line " + str(line)) if line else "")
        return reply("fail", detail)
    reply("pass")
worker()
'''

_PROBE = r'''
import os, socket, subprocess, sys
tests = [lambda: open(sys.argv[1], "rb"), lambda: open(sys.argv[2], "wb"),
         lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM).bind(("127.0.0.1", 0)),
         lambda: subprocess.run([sys.executable, "-I", "-S", "-c", "pass"], check=True)]
for op in tests:
    try: op()
    except PermissionError: continue
    except OSError as e:
        if e.errno in (1, 13): continue
        raise
    raise SystemExit("sandbox probe unexpectedly permitted operation")
print('ok')
'''

@functools.lru_cache(maxsize=1)
def _config():
    if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").is_file():
        raise RuntimeError("macOS sandbox-exec unavailable")
    p = Path(os.environ.get("MBPP_PYTHON", sys.executable))
    if not p.is_absolute() or not p.is_file():
        raise RuntimeError("invalid trusted Python path")
    exe = str(p.resolve())
    info = "import json,os,sys,sysconfig as s; print(json.dumps([s.get_path('stdlib'),s.get_path('platstdlib'),s.get_config_var('LIBDIR'),s.get_config_var('LDLIBRARY'),sys.base_prefix]))"
    std, plat, lib, libname, base = json.loads(subprocess.check_output([exe, "-I", "-S", "-c", info], timeout=5, env={"LC_ALL":"C"}))
    roots = {std, plat, "/System/Library", "/usr/lib", "/Library/Apple/System/Library", "/private/var/db/dyld"}
    files = {exe, "/dev/null", "/dev/random", "/dev/urandom", str(Path(base) / "Python")}
    if lib and libname:
        files.add(str(Path(lib) / libname))
    filters = [f"(subpath {json.dumps(str(Path(x).resolve()))})" for x in roots]
    filters.extend(f"(literal {json.dumps(x)})" for x in files)
    ancestors = {str(a) for f in files | roots for a in Path(f).parents}
    meta = " ".join(f"(literal {json.dumps(a)})" for a in ancestors)
    # dyld's shared-cache lookup on this macOS build reads the root directory
    # itself. A literal grants no recursive access to files or directories below it.
    profile = "\n".join(["(version 1)", "(deny default)", "(allow sysctl-read)",
        '(allow file-read-data (literal "/"))',
        "(allow process-info* (target self))", f"(allow process-exec (literal {json.dumps(exe)}))",
        "(allow file-read* file-map-executable " + " ".join(filters) + ")",
        "(allow file-read-metadata " + meta + ")"])
    return ["/usr/bin/sandbox-exec", "-p", profile, exe, "-I", "-S", "-B", "-c"]

def _result(status, detail=""):
    return {"status": status, "detail": detail[:150]}

@functools.lru_cache(maxsize=1)
def _rss_reader():
    kernel = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    fn = kernel.proc_pidinfo
    fn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    fn.restype = ctypes.c_int
    def read(pid):
        buf = (ctypes.c_uint64 * 32)()
        n = fn(pid, 4, 0, ctypes.byref(buf), ctypes.sizeof(buf))
        if n < 16:
            raise OSError(ctypes.get_errno(), "could not read sandbox RSS")
        return buf[1]
    return read

@functools.lru_cache(maxsize=1)
def _ready():
    cfg = _config()
    read = _rss_reader()
    if read(os.getpid()) <= 0:
        raise RuntimeError("RSS guard unavailable")
    with tempfile.TemporaryDirectory() as d:
        private, output = Path(d)/"sentinel", Path(d)/"write-probe"
        private.write_text("sandbox sentinel", encoding="utf-8")
        p = subprocess.run([*cfg, _PROBE, str(private), str(output)], cwd="/", env={"LC_ALL":"C"},
                           capture_output=True, timeout=8)
        if p.returncode or p.stdout.strip() != b"ok" or output.exists():
            raise RuntimeError("OS sandbox probe failed: " + p.stderr.decode(errors="replace")[-130:])
    return cfg

def _one(cfg, code, setup, test):
    read_rss = _rss_reader()
    with tempfile.TemporaryFile() as payload:
        payload.write(json.dumps([code, setup, test]).encode()); payload.seek(0)
        p = subprocess.Popen([*cfg, _WORKER], stdin=payload, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env={"LC_ALL":"C"}, cwd="/", start_new_session=True)
        deadline = time.monotonic() + 10
        streams = {"stdout":bytearray(), "stderr":bytearray()}
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(p.stdout, selectors.EVENT_READ, "stdout")
                poll.register(p.stderr, selectors.EVENT_READ, "stderr")
                while poll.get_map():
                    if time.monotonic() > deadline:
                        return _result("timeout", "wall clock limit")
                    if p.poll() is None:
                        try:
                            if read_rss(p.pid) > 384 * 1024**2:
                                return _result("resource_limit", "resident memory")
                        except OSError:
                            if p.poll() is None:
                                return _result("infra_error", "RSS guard failed")
                    for key, _ in poll.select(0.025):
                        data = os.read(key.fd, 4097)
                        if not data:
                            poll.unregister(key.fileobj)
                            continue
                        streams[key.data].extend(data)
                        if len(streams[key.data]) > 4096:
                            return _result("resource_limit", "output cap")
            rc = p.wait(timeout=max(0.01, deadline-time.monotonic()))
            if rc == -signal.SIGXCPU:
                return _result("timeout", "CPU limit")
            if rc:
                return _result("infra_error", f"worker exit {rc}: " + streams["stderr"].decode(errors="replace")[-100:])
            answer = json.loads(streams["stdout"])
            if not isinstance(answer,dict) or answer.get("status") not in {"pass","fail","unsupported","resource_limit","infra_error"}:
                return _result("infra_error", "invalid worker reply")
            return _result(answer["status"], str(answer.get("detail","")))
        except subprocess.TimeoutExpired:
            return _result("timeout", "wall clock limit")
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdout.close(); p.stderr.close()

def check(code, setup, tests):
    tests = list(tests)
    if not tests:
        return []
    if not isinstance(code,str) or len(code) > 32_768:
        return [_result("unsupported", "candidate source length/type") for _ in tests]
    if not isinstance(setup,str) or len(setup) > 32_768 or any(not isinstance(t,str) or len(t)>32_768 for t in tests):
        return [_result("infra_error","invalid trusted test input") for _ in tests]
    try:
        cfg = _ready()
    except Exception as exc:
        return [_result("infra_error", str(exc)) for _ in tests]
    out = []
    for test in tests:
        try:
            out.append(_one(cfg,code,setup,test))
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            out.append(_result("infra_error", type(exc).__name__))
    return out

def smoke_test():
    expected = ["pass", "fail", "unsupported"]
    results = check("def f(x):\n    return x+1", "", ["assert f(1)==2","assert f(1)==4"])
    results += check("import os\ndef f(): return 1", "", ["assert f()==1"])
    return {"ok": [r["status"] for r in results] == expected, "results": results}
