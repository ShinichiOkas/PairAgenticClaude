#!/usr/bin/env python3
"""Pair Agent を各 PC の ~/.claude と ~/.gemini へ配る（install.bat・install.sh の中身）。

配る物:
  home-claude/CLAUDE.md            -> ~/.claude/CLAUDE.md
  home-claude/GEMINI.md            -> ~/.gemini/GEMINI.md          （CLAUDE.md と同じ内容）
  home-claude/skills/<名前>/       -> ~/.claude/skills/ と ~/.gemini/config/skills/
  home-claude/hooks/*.py           -> ~/.claude/hooks/             （settings.json へは項目を足すだけ）
  tools/ の一部                    -> ~/.claude/pair-agent/tools/
  pair-agent-skills（別リポジトリ）-> ~/.claude/pair-agent         （clone または pull）
                                      ~/.gemini/config/pair-agent は同じ場所へのリンク
外す物: home-claude/retired.txt にある物だけ。

上書き・取り外しの前の中身は ~/.claude/backups/pair-agent/<日時>/ に残す。
2 回目の実行は何も変えない。配布先で直されていたファイルは、退避して名前を知らせる。

使い方:
  install_home.py                配る
  install_home.py --check        配布元との差を調べるだけ（差があれば終了コード 1）
  install_home.py --uninstall    配った物を外す（~/.claude/pair-agent は残す）
  install_home.py --project      今のフォルダの GEMINI.md を CLAUDE.md と同じ内容にする
  --no-learning                  pair-agent-skills の clone・pull をしない
終了コード: 0=成功  1=失敗または差がある。標準ライブラリだけで動く。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "home-claude"
URL = os.environ.get("PAIR_AGENT_SKILLS_URL", "https://github.com/ShinichiOkas/pair-agent-skills.git")
TOOLS = ("survey-dev-prefs.py", "derive_roles.py", "simulate_mk.py", "check_skills.py", "check_report.py",
         "emit_claude.py", "emit_agents.py", "run_workflow.py", "deny_read.py", "measure_agent_usage.py",
         "design_graph.py")
MAX_CHARS, MAX_BYTES = 4000, 24000  # 全体の規則の上限。バイトは Antigravity が切り捨てる大きさ


def say(msg: str) -> None:
    print(f"[pair-agent] {msg}")


def body(p: Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def digest(p: Path) -> str:
    return hashlib.sha256(body(p)).hexdigest()


class Home:
    def __init__(self, home: Path):
        self.claude = home / ".claude"
        self.gemini = home / ".gemini"
        self.learning = self.claude / "pair-agent"
        self.link = self.gemini / "config" / "pair-agent"
        self.manifest = self.claude / "pair-agent-install.json"
        self.backup = self.claude / "backups" / "pair-agent" / datetime.now().strftime("%Y%m%d-%H%M%S")

    def keep(self, p: Path) -> Path:
        """p を退避先へ移す。"""
        top = "claude" if p.is_relative_to(self.claude) else "gemini"
        dest = self.backup / top / p.relative_to(self.claude if top == "claude" else self.gemini)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
        return dest


def plan(h: Home) -> list[tuple[Path, Path]]:
    """(配布元, 配布先) の一覧。"""
    out = [(SRC / "CLAUDE.md", h.claude / "CLAUDE.md"), (SRC / "GEMINI.md", h.gemini / "GEMINI.md")]
    for skill in sorted((SRC / "skills").glob("*/SKILL.md")):
        for f in sorted(skill.parent.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                rel = f.relative_to(SRC / "skills")
                out += [(f, h.claude / "skills" / rel), (f, h.gemini / "config" / "skills" / rel)]
    out += [(f, h.claude / "hooks" / f.name) for f in sorted((SRC / "hooks").glob("*.py"))]
    out += [(ROOT / "tools" / t, h.learning / "tools" / t) for t in TOOLS if (ROOT / "tools" / t).is_file()]
    return out


def retired(h: Home) -> list[Path]:
    out = []
    for line in (SRC / "retired.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        top, _, rel = line.partition(":")
        base = {"claude": h.claude, "gemini": h.gemini}[top]
        parts = Path(rel).parts
        if len(parts) < 2 or ".." in parts or Path(rel).is_absolute():
            raise SystemExit(f"[pair-agent] retired.txt の行が不正: {line}")
        out.append(base / rel)
    return out


def check_source() -> list[str]:
    bad = []
    text = body(SRC / "CLAUDE.md")
    if text != body(SRC / "GEMINI.md"):
        bad.append("home-claude の CLAUDE.md と GEMINI.md の内容が違う")
    if len(text.decode("utf-8")) > MAX_CHARS or len(text) > MAX_BYTES:
        bad.append(f"全体の規則が上限（{MAX_CHARS} 字・{MAX_BYTES} バイト）を超えている")
    return bad


def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def same_place(a: Path, b: Path) -> bool:
    return a.exists() and b.exists() and os.path.realpath(a) == os.path.realpath(b)


def sync_learning(h: Home) -> bool:
    d = h.learning
    if (d / ".git").exists():
        r = git("pull", "--ff-only", "-q", cwd=d)
        if r.returncode:
            say(f"注意: ~/.claude/pair-agent を更新できなかった（今の中身のまま続ける）: {r.stderr.strip()[:300]}")
        return True
    tmp = d.with_name("pair-agent.clone-tmp")
    r = git("clone", "-q", URL, str(tmp))
    if r.returncode:
        say(f"失敗: pair-agent-skills を取得できなかった: {r.stderr.strip()[:300]}")
        return False
    if d.exists():  # 前の install が写しただけのフォルダ。この PC にしか無いファイルを戻す
        old = h.keep(d)
        local = [f for f in old.rglob("*") if f.is_file() and not (tmp / f.relative_to(old)).exists()]
        for f in local:
            dest = tmp / f.relative_to(old)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
        say(f"~/.claude/pair-agent を git の clone に替えた。この PC にだけあった {len(local)} 件を残した。前の中身: {old}")
    tmp.rename(d)
    return True


def link_learning(h: Home) -> None:
    if same_place(h.link, h.learning):
        return
    h.link.parent.mkdir(parents=True, exist_ok=True)
    if h.link.is_symlink():
        h.link.unlink()
    elif h.link.exists():
        say(f"~/.gemini/config/pair-agent を退避した: {h.keep(h.link)}")
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(h.link), str(h.learning)], check=True, capture_output=True)
    else:
        h.link.symlink_to(h.learning, target_is_directory=True)
    say("~/.gemini/config/pair-agent を ~/.claude/pair-agent へのリンクにした")


def merge_hooks(h: Home, *extra: str) -> bool:
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "merge_claude_hooks.py"),
                        "--settings", str(h.claude / "settings.json"), *extra])
    return r.returncode == 0


def install(h: Home, learning: bool) -> int:
    bad = check_source()
    for b in bad:
        say("失敗: " + b)
    if bad:
        return 1
    ok = sync_learning(h) if learning else True
    h.learning.mkdir(parents=True, exist_ok=True)
    link_learning(h)
    try:
        last = json.loads(h.manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        last = {}
    now, changed = {}, 0
    for src, dest in plan(h):
        want = digest(src)
        now[str(dest)] = want
        if dest.is_file() and digest(dest) == want:
            continue
        if dest.exists():
            edited = str(dest) in last and digest(dest) != last[str(dest)]
            old = h.keep(dest)
            if edited:
                say(f"注意: 配布先で直されていた {dest} を上書きした。要る内容なら配布元へ移す。前の中身: {old}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        changed += 1
    gone = [h.keep(p) for p in retired(h) if p.exists()]
    ok = merge_hooks(h) and ok
    if now != last:
        h.manifest.write_text(json.dumps(now, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    say(f"配った・更新した {changed} 件、外した {len(gone)} 件")
    if h.backup.exists():
        say(f"前の中身: {h.backup}")
    if not ok:
        say("終わっていない手順がある（上の「失敗」を見る）")
    return 0 if ok else 1


def check(h: Home) -> int:
    bad = check_source()
    bad += [f"違う・無い: {d}" for s, d in plan(h) if not d.is_file() or digest(s) != digest(d)]
    bad += [f"外し残し: {p}" for p in retired(h) if p.exists()]
    if not same_place(h.link, h.learning):
        bad.append(f"リンクが無い: {h.link}")
    for b in bad:
        say(b)
    say("差は無い" if not bad else f"差が {len(bad)} 件ある")
    return 1 if bad else 0


def uninstall(h: Home) -> int:
    merge_hooks(h, "--remove")
    n = 0
    for _src, dest in plan(h):
        if dest.is_file() and not dest.is_relative_to(h.learning):
            h.keep(dest)
            n += 1
    if h.manifest.exists():
        h.keep(h.manifest)
    say(f"{n} 件を外した。前の中身: {h.backup}。~/.claude/pair-agent は残した")
    return 0


def project(d: Path) -> int:
    c, g = d / "CLAUDE.md", d / "GEMINI.md"
    if not c.is_file():
        say("このフォルダに CLAUDE.md が無い")
        return 1
    if g.is_file() and body(g) != body(c) and g.stat().st_mtime > c.stat().st_mtime:
        say("GEMINI.md の方が新しく、内容が違う。どちらが正しいか見てから揃える")
        return 1
    shutil.copyfile(c, g)
    if len(body(c)) > MAX_BYTES:
        say(f"注意: {len(body(c))} バイトある。Antigravity は {MAX_BYTES} バイトで切り捨てる")
    say("GEMINI.md を CLAUDE.md と同じ内容にした")
    return 0


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--home", type=Path, default=Path.home())
    g = ap.add_mutually_exclusive_group()
    for name in ("check", "uninstall", "project"):
        g.add_argument("--" + name, action="store_true")
    ap.add_argument("--no-learning", action="store_true")
    a = ap.parse_args(argv)
    h = Home(a.home)
    if a.project:
        return project(Path.cwd())
    if a.check:
        return check(h)
    if a.uninstall:
        return uninstall(h)
    return install(h, learning=not a.no_learning)


if __name__ == "__main__":
    sys.exit(main())
