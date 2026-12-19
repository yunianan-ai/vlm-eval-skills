"""Install both skills into the current project and query Codex discovery."""
import argparse
import json
from pathlib import Path
import queue
import shlex
import shutil
import subprocess
import sys
import threading
import time

SOURCE = Path(__file__).resolve().parent / "skills"
NAMES = ("vlm-claim-evidence-mapper", "judge-bias-auditor")
ROOTS = {"codex": ".agents", "claude": ".claude", "cursor": ".cursor",
         "antigravity": ".agents"}


def files(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
            if "__pycache__" not in p.parts and p.suffix != ".pyc" and p.is_file()}


def install(root, check):
    pending = []
    for name in NAMES:
        src, dst = SOURCE / name, root / name
        if not (src / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: " + name + "\n"):
            raise ValueError(f"技能声明异常 {src}")
        if dst.exists() or dst.is_symlink():
            if dst.is_symlink() or not dst.is_dir() or files(src) != files(dst):
                raise ValueError(f"已有不同版本，未覆盖。请先备份并移走 {dst}")
        elif check:
            raise ValueError(f"缺少目录 {dst}")
        else:
            pending.append((src, dst))
    for src, dst in pending:
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"文件已就绪 {root}", flush=True)


def discover():
    # Read newline-delimited JSON-RPC without blocking on notifications.
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("未找到 Codex CLI")
    messages = queue.Queue()
    process = subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 20

    def read():
        for line in process.stdout:
            messages.put(line)
        messages.put(None)

    def rpc(method, params, request_id=None):
        request = {"method": method, "params": params}
        if request_id is not None:
            request["id"] = request_id
        process.stdin.write((json.dumps(request) + "\n").encode())
        process.stdin.flush()
        while request_id is not None:
            line = messages.get(timeout=max(0, deadline - time.monotonic()))
            if line is None:
                raise RuntimeError("Codex 提前退出")
            reply = json.loads(line)
            if reply.get("id") == request_id:
                if "error" in reply:
                    raise RuntimeError(reply["error"]["message"])
                return reply["result"]

    threading.Thread(target=read, daemon=True).start()
    try:
        rpc("initialize", {"clientInfo": {"name": "vlm_eval_check", "version": "1.0"}}, 1)
        rpc("initialized", {})
        return rpc("skills/list", {"cwds": [str(Path.cwd())], "forceReload": True}, 2)["data"]
    finally:
        process.stdin.close()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=ROOTS, default="codex")
    parser.add_argument("--check", action="store_true", help="Verify without copying")
    args = parser.parse_args()
    root = Path.cwd() / ROOTS[args.host] / "skills"
    install(root, args.check)
    script = str(Path(__file__).resolve())
    command = (f'& "{sys.executable}" "{script}"' if sys.platform == "win32"
               else shlex.join([sys.executable, script]))
    print(f"复查命令  {command} --host {args.host} --check")
    print("在当前项目新建会话，核对技能列表中的", " 和 ".join(NAMES), flush=True)
    if args.host != "codex":
        print("此宿主需手动核实发现状态。")
        return 2 if args.check else 0
    try:
        rows = discover()
        enabled = {(s["name"], Path(s["path"]).resolve()) for row in rows
                   for s in row["skills"] if s.get("enabled") is True}
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, queue.Empty) as exc:
        print(f"宿主未验证（{str(exc) or '查询超时'}）。可先跑 README 离线示例。")
        return 2 if args.check else 0
    missing = False
    for name in NAMES:
        found = (name, (root / name / "SKILL.md").resolve()) in enabled
        print(name, "已被 Codex 发现并启用" if found else "未发现或未启用本项目副本")
        missing |= not found
    return 2 if missing else 0


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("Please install Python 3.9+")
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
