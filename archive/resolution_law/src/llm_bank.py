"""Token-exact independently seeded nested banks and dev calibration with mlx-lm."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import time

from bank_common import (append_problem,digest,extend_from_seal,guard,load_manifest,recover,
                         reserve_extension_work,run_folder,seed_for,settle_extension_work)
from grading import countdown_grade, grader_hash, math_grade


def prompt_ids(tokenizer, rule, problem):
    messages = [{"role": "system", "content": rule["system"]}, *rule["examples"]]
    if "numbers" in problem:
        question=f"Target: {problem['target']}\nNumbers: {problem['numbers']}"
    elif "test_list" in problem:
        question="Task: "+problem["text"]+"\nPublic test:\n"+problem["test_list"][0]
    else:
        question=problem["problem"]
    messages.append({"role": "user", "content": question})
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                         enable_thinking=rule["thinking"])
    return list(tokenizer.encode(text + rule["assistant_prefill"], add_special_tokens=False))


def outcome(cell, text, problem, truncated):
    if cell=="L4":
        from mbpp_grade import grade
        return grade(text,problem)
    if cell in ("L3", "L3b"):
        if cell == "L3b":
            text = text.rsplit("Equation:", 1)[-1].strip() if "Equation:" in text else ""
        return countdown_grade(text, problem["numbers"], problem["target"])
    return math_grade(text, problem["answer"], thinking=cell == "L2", truncated=truncated)


class Decoder:
    def __init__(self, model, tokenizer, manifest):
        import mlx.core as mx
        from mlx_lm.generate import BatchGenerator
        from mlx_lm.sample_utils import apply_top_p
        self.mx = mx
        self.eos = set(tokenizer.eos_token_ids)
        assert self.eos == set(manifest["sampler"]["eos"])
        self.engine_type = BatchGenerator
        self.model = model
        self.m = manifest
        temperature, top_p = (manifest["sampler"][k] for k in ("temperature", "top_p"))

        @mx.compile
        def sample(lp, key):
            return mx.random.categorical(apply_top_p(lp, top_p) * (1.0 / temperature), key=key)
        self.sample = sample

    def sampler(self, seed):
        pos = 0
        def draw(lp):
            nonlocal pos
            key = (seed + pos * 11400714819323198485) & ((1 << 64) - 1)
            pos += 1
            return self.sample(lp, self.mx.random.key(key))
        return draw

    def generate(self, requests):
        if not requests:
            return [], 0.0, 0.0
        assert len({r["seed"] for r in requests}) == len(requests)
        max_context = max(len(r["input"]) + r["remaining"] for r in requests)
        # Q3 has four times the KV storage per token of the grouped-query math model.
        # Bound the count of *active* tokens, including the longest possible suffix.
        kv_tokens = 26000 if self.m["model"] == "Q3" else 95000
        batch = min(self.m["max_batch"], kv_tokens // max_context)
        if batch < 1:
            raise ValueError("Context exceeds the bank memory budget")
        prefill = 1 if self.m["model"] == "Q3" else min(8,batch)
        gen = self.engine_type(self.model, max_tokens=self.m["cap"], stop_tokens=[[e] for e in sorted(self.eos)],
                               completion_batch_size=batch, prefill_batch_size=prefill)
        start = time.monotonic()
        try:
            uids = gen.insert([r["input"] for r in requests], max_tokens=[r["remaining"] for r in requests],
                              samplers=[r.get("sampler") or self.sampler(r["seed"]) for r in requests])
            tokens = {u: [] for u in uids}
            track = {u:[] for u,r in zip(uids,requests,strict=True) if self.m["cell"]=="L1" and
                     self.m["purpose"] in ("atlas","atlas_extension") and r["kind"]=="base"}
            finished = {}
            with gen.stats() as stats:
                while responses := gen.next_generated():
                    recorded=[r for r in responses if r.uid in track]
                    if recorded:
                        lp=self.mx.stack([r.logprobs for r in recorded]).astype(self.mx.float32)
                        lp=lp-self.mx.logsumexp(lp,axis=-1,keepdims=True)
                        h=-self.mx.sum(self.mx.where(self.mx.isfinite(lp),self.mx.exp(lp)*lp,0.0),axis=-1)
                        for r,value in zip(recorded,h.reshape(-1).tolist(),strict=True):
                            track[r.uid].append(value)
                    for response in responses:
                        tokens[response.uid].append(int(response.token))
                        if response.finish_reason is not None:
                            finished[response.uid] = response.finish_reason
            assert set(finished) == set(uids)
            assert stats.generation_tokens == sum(map(len,tokens.values()))
            self.mx.synchronize()
            return [(tokens[u], finished[u],track.get(u)) for u in uids], time.monotonic()-start, stats.decode_time
        finally:
            gen.close()


def generate_block(decoder, tokenizer, m, pids, questions, prompts, sampler_sha):
    result = defaultdict(list)
    bases = {}
    run_id = run_folder().name
    def request(pid, kind, base, tau, lane):
        prefix = bases[(pid,base)]["gen_ids"][:tau] if tau else []
        tokens = prompts[pid] + prefix
        assert len(prefix) == tau
        return dict(pid=pid, kind=kind, base=base, tau=tau, lane=lane, input=tokens,
                    remaining=m["cap"]-tau, seed=seed_for(run_id, pid, kind, base, tau, lane))

    def execute(reqs):
        generations, elapsed, decode_time = decoder.generate(reqs)
        total = sum(len(tokens) for tokens, _, _ in generations)
        for r, (tokens, finish, entropy) in zip(reqs, generations, strict=True):
            pid, tau = r["pid"], r["tau"]
            prefix = bases[(pid,r["base"])]["gen_ids"][:tau] if tau else []
            assert r["input"] == prompts[pid] + prefix and len(tokens) <= r["remaining"] == m["cap"]-tau
            text = tokenizer.decode([t for t in prefix+tokens if t not in decoder.eos])
            formatted, correct, answer = outcome(m["cell"], text, questions[pid], finish == "length")
            row = dict(kind=r["kind"], base_id=r["base"], tau=tau, cont_id=r["lane"],
                       prefix_len=tau, prefix_sha=digest(r["input"]), prompt_hash=digest(prompts[pid]),
                       gen_ids=tokens, gen_len=len(tokens), prefill_tokens=len(r["input"]), max_tokens=r["remaining"],
                       finished=finish == "stop", truncated=finish == "length", format_ok=bool(formatted),
                       correct=int(correct), answer=answer, seed=r["seed"], sampler_hash=sampler_sha,
                       grader_hash=m["grader_sha"], decode_batch_s_share=elapsed*len(tokens)/total,
                       decode_only_s_share=decode_time*len(tokens)/total)
            if r["kind"] == "base":
                bases[(pid,r["base"])] = row
                row["prompt_ids"] = prompts[pid]
                if entropy is not None:
                    assert len(entropy)==len(tokens)
                    row["next_token_entropy_nats"]=entropy
            result[pid].append(row)

    roots = [request(p, "fresh", -1, 0, j) for p in pids for j in range(m["K"])]
    roots += [request(p, "base", b, 0, -1) for p in pids for b in range(m["B"])]
    execute(roots)
    children = []
    for p in pids:
        for b in range(m["B"]):
            base = bases[(p,b)]
            for tau in m["depths"]:
                for j in range(m["K"]):
                    if base["gen_len"] > tau:
                        children.append(request(p, "cont", b, tau, j))
                    else:
                        result[p].append(dict(kind="resolved", base_id=b, cont_id=j, tau=tau,
                            prefix_len=base["gen_len"], prefix_sha=digest(prompts[p]+base["gen_ids"]),
                            prompt_hash=base["prompt_hash"], gen_ids=[], gen_len=0, prefill_tokens=0,
                            max_tokens=0, finished=base["finished"], truncated=base["truncated"],
                            format_ok=base["format_ok"], correct=base["correct"], answer=base["answer"],
                            seed=None, sampler_hash=sampler_sha, grader_hash=m["grader_sha"],
                            decode_batch_s_share=0.0, decode_only_s_share=0.0))
    for start in range(0, len(children), m["request_window"]):
        execute(children[start:start+m["request_window"]])
    return result


def main():
    import mlx.core as mx
    from mlx_lm import load

    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    m = load_manifest(args.manifest)
    assert m["cell"] in {"L1","L2","L3","L3b","L4","L5"}
    selected_grader=grader_hash
    if m["cell"]=="L4":
        from mbpp_grade import grader_hash as selected_grader,prepare
        prepare()
    assert selected_grader()==m["grader_sha"]
    assert m["expect_rows"] == len(m["problem_ids"]) * m["rows_per_problem"]
    assert m["rows_per_problem"] == m["K"] + m["B"] + m["K"]*m["B"]*len(m["depths"])
    assert list(sorted(set(m["depths"]))) == m["depths"] and all(0 < t < m["cap"] for t in m["depths"])
    assert guard.sha256_file(m["problems_file"]) == m["problems_sha"]
    sampler_sha = digest(dict(model_sha=m["model_sha"], sampler=m["sampler"], prompt=m["prompt"], cap=m["cap"]))
    assert sampler_sha == m["sampler_hash"]
    checksum = guard.sha256_file(args.manifest)
    ids = m["problem_ids"]
    output = run_folder() / "rows.jsonl"
    start = recover(output, ids, m["rows_per_problem"], checksum, args.resume)
    start = extend_from_seal(output,start,m,checksum)
    catalog = json.loads(Path(m["problems_file"]).read_text())
    questions = {pid: catalog[pid] for pid in ids}
    del catalog
    model, tokenizer = load(m["model_path"])
    assert mx.default_device() == mx.Device(mx.gpu)
    mx.set_cache_limit(512 * 1024**2)
    decoder = Decoder(model, tokenizer, m)
    prompts = {p: prompt_ids(tokenizer, m["prompt"], questions[p]) for p in ids}
    with output.open("a") as f:
        for i in range(start, len(ids), m["block_size"]):
            pids = ids[i:i+m["block_size"]]
            ticket=reserve_extension_work(m,pids)
            result = generate_block(decoder, tokenizer, m, pids, questions, prompts, sampler_sha)
            for pid in pids:
                append_problem(f, result[pid], m, checksum, pid)
                settle_extension_work(ticket,f,result[pid],m)
            print(json.dumps(dict(completed=i+len(pids), total=len(ids))), flush=True)


if __name__ == "__main__":
    main()
