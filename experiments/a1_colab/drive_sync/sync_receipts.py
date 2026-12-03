"""Send completed W1 receipts from an existing Colab VM to an Apps Script web app."""

import argparse
import base64
from collections import deque
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MAC_CONFIG = Path.home() / ".config/a1-drive-sync/config.json"
VM_STATE = Path("/content/.a1-drive-sync")
VM_SCRIPT = "a1-drive-sync.py"
RECEIPTS = Path("/content/a1-w1-receipts")
MAX_BYTES = 2 * 1024 * 1024
KEY_PATTERN = re.compile(r"[a-f0-9]{64}")
ENDPOINT_PATTERN = re.compile(
    r"https://script\.google\.com/(?:macros|a/macros/[a-zA-Z0-9.-]+)/s/[A-Za-z0-9_-]+/exec"
)


def save_config(path, config):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(config, handle)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def check_config(config):
    key = config.get("key") if isinstance(config, dict) else None
    if not isinstance(key, str) or not KEY_PATTERN.fullmatch(key):
        raise ValueError("上传密钥应是 64 个小写十六进制字符。")
    url = config.get("url")
    if not isinstance(url, str) or not ENDPOINT_PATTERN.fullmatch(url):
        raise ValueError("请填写 Apps Script 部署时给出的 https://script.google.com/.../exec 地址。")
    return config


def upload(config, prefix, raw):
    digest = hashlib.sha256(raw).hexdigest()
    name = f"{prefix}-{digest}.json"
    signature = hmac.new(config["key"].encode("ascii"), name.encode("ascii"), "sha256").hexdigest()
    payload = {"name": name, "signature": signature, "data": base64.b64encode(raw).decode("ascii")}
    request = Request(config["url"], json.dumps(payload).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=30) as response:
            reply = json.loads(response.read(4096))
    except HTTPError as error:
        raise RuntimeError(f"Google 返回 HTTP {error.code}") from None
    except (URLError, TimeoutError):
        raise RuntimeError("无法连接 Google Apps Script 或请求超时。") from None
    except ValueError:
        raise RuntimeError("收到的不是 JSON 回执。检查 /exec 地址和「任何人」访问设置。") from None
    if not isinstance(reply, dict) or reply.get("ok") is not True or reply.get("sha256") != digest:
        detail = reply.get("error", "invalid_response") if isinstance(reply, dict) else "invalid_response"
        raise RuntimeError(f"Drive 未确认写入（{detail}）。")
    return name


def test_upload(config):
    name = upload(config, "drive-sync-test", b'{"kind":"a1-drive-sync-test"}\n')
    print(f"Drive 已确认 {name}")


def sync_pass(config, sent):
    for path in sorted(RECEIPTS.glob("*/*/*.json")):
        if (VM_STATE / "stop").exists():
            return
        if path in sent:
            continue
        plan, run, _ = path.relative_to(RECEIPTS).parts
        if not KEY_PATTERN.fullmatch(plan) or not re.fullmatch(r"[a-f0-9]{32}", run):
            continue
        if not re.fullmatch(r"[0-9]{1,12}", path.stem):
            continue
        try:
            with path.open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                print(f"跳过超过 2 MiB 的回执 {path}", flush=True)
                continue
            receipt = json.loads(raw)
        except (OSError, ValueError):
            # The worker opens the final path before completing the write.
            continue
        if (not isinstance(receipt, dict) or receipt.get("plan_sha256") != plan
                or not isinstance(receipt.get("cell"), dict) or receipt["cell"].get("index") != int(path.stem)
                or not isinstance(receipt.get("records"), list)):
            continue
        try:
            name = upload(config, f"w1-{plan}-{run}-{path.stem}", raw)
        except RuntimeError as error:
            print(f"待重试 {path} {error}", flush=True)
            return
        sent.add(path)
        print(f"已上传 {name}", flush=True)


def watch():
    sent = set()
    stop = VM_STATE / "stop"
    print("同步器已启动，每轮间隔 5 分钟。", flush=True)
    while not stop.exists():
        config = check_config(json.loads((VM_STATE / "config.json").read_text()))
        sync_pass(config, sent)
        for _ in range(30):
            if stop.exists():
                return
            time.sleep(10)


def launch(config):
    VM_STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    config_path = VM_STATE / "config.json"
    stop = VM_STATE / "stop"
    with (VM_STATE / "sync.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if stop.exists():
                raise RuntimeError("同步器正在停止，稍后重试 start。") from None
            if json.loads(config_path.read_text()) != config:
                raise RuntimeError("请先 pause，再用新配置 start。") from None
            print("同步器已运行。")
            return
        test_upload(config)
        save_config(config_path, config)
        stop.unlink(missing_ok=True)
        with (VM_STATE / "sync.log").open("a") as log:
            worker = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "_watch"],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True, pass_fds=(lock.fileno(),),
            )
        print(f"同步进程已启动（PID {worker.pid}）。")


def status():
    lock_path = VM_STATE / "sync.lock"
    if not lock_path.exists():
        print("此实例尚无同步器。")
        return
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            print("同步器已停止。")
        except BlockingIOError:
            print("同步器运行中。")
    log = VM_STATE / "sync.log"
    if log.exists():
        with log.open() as handle:
            print("".join(deque(handle, maxlen=8)), end="")


def mac_action(action, session):
    if action == "key":
        config = json.loads(MAC_CONFIG.read_text()) if MAC_CONFIG.exists() else {}
        if "key" not in config:
            config["key"] = secrets.token_hex(32)
            save_config(MAC_CONFIG, config)
        subprocess.run(["pbcopy"], input=config["key"], text=True, check=True)
        print("专用上传密钥已复制到剪贴板，请粘贴到 Apps Script 的 UPLOAD_KEY。")
        return

    if action in {"setup", "start"} and not MAC_CONFIG.exists():
        raise ValueError("请先运行 key 并完成 Apps Script 部署。")
    if action == "setup":
        config = json.loads(MAC_CONFIG.read_text())
        config["url"] = input("粘贴 Apps Script 的 /exec 地址后按回车：").strip()
        test_upload(check_config(config))
        save_config(MAC_CONFIG, config)
        return

    data = ""
    if action == "start":
        config = check_config(json.loads(MAC_CONFIG.read_text()))
        data = json.dumps(config)
        subprocess.run(["colab", "upload", "-s", session, __file__, VM_SCRIPT], check=True)
    # Use the existing-session SSH mode. The key travels on stdin, outside the CLI's command line.
    subprocess.run(
        ["colab", "ssh", "-s", session, "--", "python3", f"/content/{VM_SCRIPT}", f"_{action}"],
        input=data, text=True, check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("key", "setup", "start", "status", "pause"))
    parser.add_argument("--session", default="a1-math")
    internal = sys.argv[1:]
    if internal == ["_start"]:
        launch(check_config(json.load(sys.stdin)))
    elif internal == ["_watch"]:
        watch()
    elif internal == ["_status"]:
        status()
    elif internal == ["_pause"]:
        (VM_STATE / "stop").touch()
        print("已请求停止同步，当前上传结束后退出。")
    else:
        args = parser.parse_args()
        mac_action(args.action, args.session)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
