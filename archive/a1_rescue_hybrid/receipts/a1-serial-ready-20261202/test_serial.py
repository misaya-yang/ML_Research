"""Offline archive-shape acceptance. No cloud client, model, real generation or grading."""
import argparse
import ast
from contextlib import redirect_stdout
from fractions import Fraction as F
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
from unittest.mock import patch
import zipfile

import replay
import serial
from serial_tape import CAP, SCHEMA, Journal, collect, encoded, immutable, sha, validate_task


def reject(fn, message):
    try:
        fn()
    except (ValueError, RuntimeError, FileNotFoundError) as error:
        if message.lower() not in str(error).lower():
            raise AssertionError((message, str(error))) from error
        return str(error)
    raise AssertionError("Unexpected success: " + message)


class Synthetic:
    def __init__(self, spec, seed_for, fail_at=None):
        self.spec = spec
        self.seed_for = seed_for
        self.fail_at = fail_at
        self.log = []
        self.inits = 0

    def make(self, cfg):
        assert cfg == self.spec["config"]
        self.inits += 1
        def generate(namespace, text, indices, limit, stage):
            assert stage == "timing" and len(indices) == 1 and text.startswith("synthetic question ")
            warm = namespace.startswith("warm/")
            pid = namespace[5:] if warm else namespace.removeprefix("timing/").removesuffix("/0")
            assert namespace == ("warm/" + pid if warm else "timing/" + pid + "/0")
            i = indices[0]
            self.log.append((namespace, i, limit))
            if self.fail_at == (pid, i) and not warm:
                raise RuntimeError("deliberate failure after possible physical submission")
            prompt = text + cfg["answer_suffix"]
            label = "w"
            if not warm:
                if pid == "synthetic/constant":
                    label = None if i == 0 else "a"
                elif pid == "synthetic/unique":
                    label = "" if i == 5 else f"u{i}"
                elif pid == "synthetic/mixed":
                    label = "bbaababaabbbabbabbbbabbbaaabbbab"[i]
                else:
                    raise AssertionError("Non-synthetic ID")
            text_out = ("unboxed synthetic response" if label is None else "\\boxed{" + label + "}")
            return [{"pid": namespace, "sample_idx": i, "raw_output": text_out,
                     "n_tokens": 1 if warm else i%5+2, "prompt_len": len(prompt),
                     "finish_reason": "length" if not warm and i == 11 else "stop",
                     "seed": self.seed_for(cfg["model_revision"], stage, namespace, i),
                     "prompt_ids_sha256": sha(encoded([ord(c) for c in prompt]))}]
        return generate


def run_tests(source, out, tmp):
    ids = serial.select(source, 10, 6)
    with serial.public(source) as old:
        panel = json.loads(old.read("panel.json"))
        native = {name: old.read(name) for name in serial.KERNELS}
    assert len(ids) == 24 and ids == panel["development"][40:64] and not (set(ids)&set(panel["pilot"]+panel["reserve"]))
    assert len(serial.select(source, 62, 1)) == 2
    assert len(serial.development(panel, ids[:1])) == 1
    reject(lambda: serial.development(panel, ids[:1]*2), "unique")
    reject(lambda: serial.development(panel, [panel["reserve"][0]]), "reserve")
    reject(lambda: serial.select(source, 62, 2), "shard")
    bundle, public_spec = serial.package(source, ids, tmp/"public")
    assert serial.open_bundle(source, bundle)[1] == public_spec
    changed = dict(serial.parts(source, ids)[0])
    changed["ready_worker.py"] += b"\n# deliberately modified\n"
    changed_blob = serial.pack_bytes(changed)
    changed_path = tmp / ("a1-"+sha(changed_blob)+".zip")
    changed_path.write_bytes(changed_blob)
    reject(lambda: serial.open_bundle(source, changed_path), "differs")
    original = serial.bridge(source)
    serial.remote_program(original, {"nonce":"0"*32,"bundle_sha256":sha(bundle.read_bytes())}, False)

    synth_ids = ["synthetic/constant", "synthetic/unique", "synthetic/mixed"]
    q = {pid: "synthetic question " + pid for pid in synth_ids}
    cfg = dict(public_spec["config"])
    spec = {**public_spec, "ids": synth_ids,
            "prompt_text_sha256": {p: sha((v+cfg["answer_suffix"]).encode()) for p,v in q.items()}}
    # This synthetic-only archive is rejected by the production development allowlist.
    synth = serial.pack_bytes({**native, "questions.json": encoded(q), "serial_manifest.json": encoded(spec),
                               "ready_worker.py": (serial.HERE/"serial_tape.py").read_bytes()})
    digest = sha(synth)
    test_bundle = tmp / ("a1-"+digest+".zip")
    test_bundle.write_bytes(synth)
    reject(lambda: serial.open_bundle(source, test_bundle), "development")
    serial.sys.path.insert(0, str(test_bundle))
    from boxed import last_boxed
    from pool import seed_for
    from power_prefix import next_masses
    identity = {"nonce": "1"*32, "bundle_sha256": digest}
    hardware = lambda: {"gpu":"synthetic-only"}
    mock = Synthetic(spec, seed_for)
    root = tmp/"resume"
    state = tmp/"state"
    state.mkdir()
    ticket = {"session":"stub-only", **identity}
    immutable(state/"ticket.json", encoded(ticket))
    def export(k, blob):
        immutable(state/"mirror"/(k+".json"), blob)
        if k == "result":
            immutable(state/"mirror/result.sha256",(sha(blob)+"\n").encode())
    def between(row):
        if row["kind"] == "research" and row["sample_idx"] == 4:
            raise RuntimeError("deliberate clean interruption after committed request")
    def work(store=root, fn=mock, resume=False, hook=None):
        return collect(spec, q, identity, store, fn.make, hardware, last_boxed, seed_for,
                       export, resume=resume, after_request=hook)
    reject(lambda: work(hook=between), "clean interruption")
    assert Journal(root/"journal.jsonl").pending is None
    work(resume=True)
    calls_after_resume = len(mock.log)
    reject(lambda: collect(spec, q, identity, root, mock.make, hardware, last_boxed, seed_for,
                            export, resume=True, mirrored={"task-0":"f"*64}), "checkpoint conflict")
    work(resume=True)
    assert len(mock.log) == calls_after_resume
    grouped, warmups, inits = serial.load_mirror(state, ticket, spec, test_bundle)
    assert len(inits)==2 and len(warmups)==4 and calls_after_resume == 100
    research = [r for group in grouped.values() for r in group]
    assert [r["sample_idx"] for r in research] == list(range(CAP))*3
    assert len({r["seed"] for r in research}) == 96
    assert sum(not r["answer"] for r in research)==2
    duplicate_warm = [r for r in warmups if r["pid"]==synth_ids[0]]
    assert len(duplicate_warm)==2 and duplicate_warm[0]["seed"]==duplicate_warm[1]["seed"]
    assert {r["seed"] for r in warmups}.isdisjoint({r["seed"] for r in research})

    failed = tmp/"unknown"
    risky = Synthetic(spec, seed_for, fail_at=(synth_ids[0],5))
    reject(lambda: work(store=failed,fn=risky), "physical submission")
    before = list(risky.log)
    ambiguous = reject(lambda: work(store=failed,fn=risky,resume=True), "unresolved")
    assert before==risky.log
    incomplete = Journal(failed/"journal.jsonl")
    assert incomplete.pending["identity"]["sample_idx"]==5
    assert sum(r["kind"]=="research" for r in incomplete.receipts)==5
    lost = reject(lambda: work(store=tmp/"lost",fn=risky,resume=True), "journal absent")
    old = tmp/"missing"
    old.mkdir()
    (old/"identity.json").write_bytes(encoded({**identity,"manifest_sha256":sha(encoded(spec))}))
    reject(lambda: work(store=old,fn=risky,resume=True), "journal missing")
    assert before==risky.log

    complete_part = json.loads((state/"mirror/task-0.json").read_bytes())
    for field, value, expected in (("seed",-1,"seed"), ("output_sha256","0"*64,"hash"),
                                   ("prompt_ids_sha256","a"*64,"prompt")):
        part = json.loads(encoded(complete_part))
        part["receipts"][-1][field] = value
        reject(lambda: validate_task(part,spec,last_boxed,seed_for),expected)
    shortened = {**complete_part,"receipts":complete_part["receipts"][:-1]}
    reject(lambda: validate_task(shortened,spec,last_boxed,seed_for), "incomplete")

    scoring = [{"pid":r["pid"],"sample_idx":r["sample_idx"],"n_tokens":r["n_tokens"],
                "finish_reason":r["finish_reason"],"extracted_answer":r["answer"],
                "correct":int(r["answer"]=="a")} for r in research]
    graded_path = tmp/"synthetic.scored.jsonl"
    graded_path.write_bytes(b"".join(map(encoded,scoring)))
    marks = replay.read_marks(graded_path,grouped)
    bad = tmp/"bad.scored.jsonl"
    bad.write_bytes(graded_path.read_bytes()+encoded(scoring[0]))
    reject(lambda: replay.read_marks(bad,grouped),"duplicate")
    result = replay.analyze(grouped,marks)
    for arm in result[synth_ids[0]].values():
        assert arm["return_mass_by_raw_position"]=={"9":"1"}
        assert arm["expected_billed_raw_calls"]=="9" and arm["correct_return_probability"]=="1"
        assert arm["expected_elapsed_from_first_request_ns"] is None  # spans processes
    for arm in result[synth_ids[1]].values():
        assert arm["return_probability"]=="0" and arm["expected_billed_raw_calls"]=="32"
        assert arm["expected_elapsed_from_first_request_ns"] is not None
    for arms in result.values():
        for arm in arms.values():
            assert F(arm["return_probability"])+F(arm["censored_probability"])==1
    short = list(replay.prefix_events(grouped[synth_ids[2]],False,next_masses))
    assert any(0<m<1 for _,_,m in short)
    res_args=SimpleNamespace(state=state, bundle=test_bundle, scored=graded_path, out=out/"synthetic_replay")
    with redirect_stdout(io.StringIO()):
        serial.local_replay(res_args,digest,spec)
    (out/"synthetic_replay/synthetic.scored.jsonl").write_bytes(graded_path.read_bytes())
    (out/"unresolved-intent.jsonl").write_bytes((failed/"journal.jsonl").read_bytes())

    # Emulate the actual CLI text protocol. All subprocess and assignment calls are replaced.
    transport = []
    remote_files = {}
    retrieval = []
    def fake_cli(argv,**kw):
        assert argv[0] == "colab" and argv[1] in ("upload","download")
        transport.append(argv[1])
        if argv[1] == "download":
            retrieval.append(argv[-2])
            Path(argv[-1]).write_bytes(remote_files[argv[-2]])
        return SimpleNamespace(returncode=0)
    class Child:
        def __init__(self,argv,**kw):
            assert argv[:7]==["colab","exec","-s","stub-only","--timeout","0","-f"]
            transport.append("exec")
            lines = Path(argv[-1]).read_text().splitlines()
            job = ast.literal_eval(lines[0].split("=",1)[1])
            assert not job["resume"] and job["bundle_sha256"]==digest
            n = job["nonce"]
            emitted, index = [], {}
            def upload(key,data):
                h=sha(data)
                remote_files[f"a1-{n}-{h}.bin"]=data
                index[key]=h
                remote_files[f"a1-serial-{n}-index.json"]=encoded(index)
                emitted.append(f"A1SERIAL {n} {key} {h}\n")
            stub=Synthetic(spec,seed_for)
            collect(spec,q,{"nonce":n,"bundle_sha256":digest},tmp/"cli-vm",stub.make,hardware,last_boxed,seed_for,upload)
            assert len(stub.log)==99
            self.stdout=iter(emitted+[f"A1SERIALDONE {n}\n"])
        def __enter__(self): return self
        def __exit__(self,*_): return False
        def wait(self): return 0
    fake_bridge=SimpleNamespace(REMOTE=original.REMOTE,current_session=lambda name: {
        "authenticated":True,"matched":[{"variant":"GPU","hardware":"A100","locally_running":False}]})
    args=SimpleNamespace(source=source, state=tmp/"cli-local",session="stub-only",command="run",bundle=test_bundle)
    with patch.object(serial,"bridge",return_value=fake_bridge), patch.object(serial.subprocess,"run",fake_cli), \
         patch.object(serial.subprocess,"Popen",Child), redirect_stdout(io.StringIO()):
        serial.run(args,digest,spec)
        before_transport=list(transport)
        serial.run(args,digest,spec)
        assert before_transport==transport
        (args.state/"mirror/task-1.json").unlink()
        args.command="fetch"
        serial.run(args,digest,spec)
        assert (args.state/"mirror/task-1.json").is_file()
    assert transport == ["upload","exec"]+["download"]*6

    # Cross-check conditional position masses with the independent archived trace implementation on synthetic labels.
    trace_path=serial.HERE.parent/"a1-timing-handoff-20261202/trace_diagnosis.py"
    trspec=serial.importlib.util.spec_from_file_location("trace_only",trace_path)
    tr=serial.importlib.util.module_from_spec(trspec);trspec.loader.exec_module(tr)
    from exact_blocks import draw_index
    for pid, values in grouped.items():
        for name, doubling in (("single_prefix",False),("dyadic",True)):
            for index in range(1,33):
                expected=tr.trace([r["answer"] for r in values[:index] if r["answer"]],
                                  doubling,0,next_masses,draw_index)
                events=list(replay.prefix_events(values[:index],doubling,next_masses))
                assert sum((mass for _,_,mass in events),F(0))==F(expected["return_chance_same_fixed_tape"])

    return {"all_checks_pass":True,"input":"synthetic questions and generations only; frozen public ID metadata and source",
            "real_model_calls":0,"network_or_colab_calls":0,"original_archive_sha256":serial.PUBLIC_SHA,
            "archived_bridge_sha256":serial.READY_SHA,"example_development_shards":[10,11,12,13,14,15],
            "example_id_list_sha256":sha(encoded(ids)),"example_ids":len(ids),"example_pilot_overlap":0,
            "example_reserve_overlap":0,"variable_size_one_id_and_last_two_id_shard":True,
            "synthetic_rows":len(research),"synthetic_empty_or_no_boxed":2,"synthetic_length_finishes":sum(r["finish_reason"]=="length" for r in research),
            "successful_clean_resume":{"distinct_research_seeds":96,"research_calls":96,"warmup_calls":len(warmups),
                                       "initializations":len(inits),"physical_generator_calls":calls_after_resume,
                                       "repeat_after_complete_new_calls":0},
            "ambiguous_resume":{"confirmed_research_calls":5,"uncertain_next_call":1,"new_calls_after_retry":0,
                                "error":ambiguous},"lost_run_error":lost,
            "bad_cases_rejected":["duplicate ID","reserve ID","invalid shard","changed worker","nondevelopment bundle",
                                  "missing journal","workstation versus VM checkpoint conflict","native seed","decoded hash","changed prompt signature",
                                  "incomplete tape","duplicate score key"],
            "synthetic_position_crosschecks":3*2*32,"constant_returns_at_raw_position":9,
            "unique_censored_calls":32,
            "mixed_example_return_probability":{n:v["return_probability"] for n,v in result[synth_ids[2]].items()},
            "mock_cli_actions_only":transport,"verified_download_after_local_checkpoint_removed":True,
            "synthetic_raw_sha256":sha((out/"synthetic_replay/serial.raw.jsonl").read_bytes())}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,default=serial.DEFAULT_SOURCE)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as d:
        summary=run_tests(args.source,args.out,Path(d))
    (args.out/"qa.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(summary,ensure_ascii=False))
