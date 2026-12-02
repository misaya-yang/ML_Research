"""Run one independent Pi selector on a directory of public, UTF-8 material."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


BASE_URL = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
MODEL = "qwen3.8-flash"
REVISION = "cf8c2dc0fd0e23303cdd435ab603a97f6edf2daf"
SYSTEM = "You review proposed code changes. Base your decision on the supplied task and public materials."
HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get_material(reader):
    files = {}
    for path in sorted(reader.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise SystemExit(f"Expected only ordinary public files and directories at {path}")
        if path.is_file():
            payload = path.read_bytes()
            payload.decode("utf-8")
            files[path.relative_to(reader).as_posix()] = payload
    if not files:
        raise SystemExit("The reader directory is empty.")
    return files


def render(prompt, files, mode):
    if mode == "inline":
        parts = [f"--- BEGIN {name} ---\n{data.decode('utf-8')}\n--- END {name} ---" for name, data in files.items()]
        return prompt + "\n\nThe complete public files follow.\n\n" + "\n\n".join(parts)
    return prompt + "\n\nUse read_material to inspect these public files.\n" + "\n".join(files)


def run(args):
    runtime = args.runtime.resolve()
    if (runtime / "revision").read_text().strip() != REVISION:
        raise SystemExit("The Pi runtime revision does not match this experiment.")
    node = shutil.which("node")
    if not node:
        raise SystemExit("A Node executable is required.")
    key = os.environ.get("ICML_AGENT_API_KEY")
    if not key:
        raise SystemExit("ICML_AGENT_API_KEY is required for the approved DashScope endpoint.")
    files = get_material(args.reader)
    prompt = args.prompt.read_text(encoding="utf-8")
    rendered = render(prompt, files, args.mode).encode("utf-8")
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "prompt.txt").write_bytes(rendered)
    max_turns = 1 if args.mode == "inline" else args.max_turns
    model = {"id": MODEL, "maxTokens": args.max_output_tokens, "reasoning": False,
             "samplingParams": {"temperature": 0, "enable_thinking": False},
             "compat": {"maxTokensField": "max_tokens", "supportsStore": False, "supportsStrictMode": False}}
    provider = {"baseUrl": BASE_URL, "api": "openai-completions", "apiKey": "$ICML_AGENT_API_KEY", "models": [model]}
    metadata = {
        "pi_revision": REVISION, "node": subprocess.check_output([node, "--version"], text=True).strip(),
        "provider": "dashscope-singapore", "base_url": BASE_URL, "model": model, "system_prompt": SYSTEM,
        "mode": args.mode, "max_turns": max_turns, "timeout_seconds": args.timeout,
        "material_sha256": {name: sha(data) for name, data in files.items()},
        "instruction_sha256": sha(prompt.encode()), "rendered_prompt_sha256": sha(rendered),
        "read_extension_sha256": sha((HERE / "read_material.ts").read_bytes()) if args.mode == "read" else None,
    }
    save(args.output / "input.json", metadata)
    with tempfile.TemporaryDirectory(prefix="pi-selector-") as tmp:
        scratch = Path(tmp).resolve()
        reader = scratch / "material"
        reader.mkdir()
        agent_dir = scratch / "config"
        agent_dir.mkdir()
        save(agent_dir / "models.json", {"providers": {"dashscope-singapore": provider}})
        save(agent_dir / "settings.json", {"compaction": {"enabled": False}, "cacheWarming": "off",
                                          "retry": {"enabled": False, "provider": {"maxRetries": 0}}})
        code = runtime / "packages/coding-agent/src"
        command = [node, "--import", (code / "experimental/source-resolver.ts").as_uri(), str(code / "cli.ts"),
                   "--mode", "json", "--offline", "--no-session", "--no-approve", "--no-extensions", "--no-mcp",
                   "--no-skills", "--no-prompt-templates", "--no-themes", "--no-context-files",
                   "--provider", "dashscope-singapore", "--model", MODEL, "--thinking", "off", "--system-prompt", SYSTEM]
        if args.mode == "read":
            for name, data in files.items():
                dest = reader / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                dest.chmod(0o444)
            command += ["--no-builtin-tools", "--tools", "read_material", "-e", str(HERE / "read_material.ts")]
        else:
            command += ["--no-tools"]
        env = {"PATH": f"{Path(node).parent}:/usr/bin:/bin", "PI_CODING_AGENT_DIR": str(agent_dir),
               "XDG_CONFIG_HOME": str(scratch / "xdg-config"), "XDG_CACHE_HOME": str(scratch / "xdg-cache"),
               "PI_OFFLINE": "1", "PI_TELEMETRY": "0", "PI_PANEL_MAX_TURNS": str(max_turns), "ICML_AGENT_API_KEY": key}
        try:
            result = subprocess.run(command, cwd=reader, env=env, input=rendered, capture_output=True, timeout=args.timeout)
            stdout, stderr, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr, code = error.stdout or b"", error.stderr or b"", 124
    # Preserve exact provider events except if a service unexpectedly echoes its credential.
    secret = key.encode()
    redacted = secret in stdout or secret in stderr
    stdout = stdout.replace(secret, b"[REDACTED]")
    stderr = stderr.replace(secret, b"[REDACTED]")
    (args.output / "events.jsonl").write_bytes(stdout)
    (args.output / "stderr.txt").write_bytes(stderr)
    events = [json.loads(line) for line in stdout.split(b"\n") if line.strip()]
    assistant = [e["message"] for e in events if e["type"] == "message_end" and e["message"]["role"] == "assistant"]
    tools = [e for e in events if e["type"] == "tool_execution_end"]
    last = assistant[-1] if assistant else {}
    summary = {
        "exit_code": code, "redacted_credential": redacted, "assistant_turns": len(assistant),
        "stop_reasons": [m.get("stopReason") for m in assistant],
        "usage_per_turn": [m.get("usage") for m in assistant], "tool_calls": len(tools),
        "tool_errors": sum(bool(e.get("isError")) for e in tools),
        "final_text": "".join(b["text"] for b in last.get("content", []) if b["type"] == "text"),
        "last_assistant_error": last.get("errorMessage"), "events_sha256": sha(stdout),
    }
    save(args.output / "result.json", summary)
    return 0 if code == 0 and 0 < len(assistant) <= max_turns and last.get("stopReason") == "stop" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "reader", "prompt", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--mode", choices=("inline", "read"), default="inline")
    parser.add_argument("--max-turns", type=int, default=8, help="Total model replies in read mode")
    parser.add_argument("--max-output-tokens", type=int, default=1024)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    if min(args.max_turns, args.max_output_tokens, args.timeout) <= 0:
        parser.error("Budgets must be positive.")
    raise SystemExit(run(args))
