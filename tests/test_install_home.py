"""install.bat / install.sh を、一時のホームと一時の学びのリポジトリで実際に走らせて確かめる。"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _bash():
    if os.name != "nt":
        return shutil.which("bash")
    git = Path(shutil.which("git") or "git")  # System32 の bash（WSL）でなく Git 付属の物を使う
    return next((str(d / "bin" / "bash.exe") for d in git.parents if (d / "bin" / "bash.exe").is_file()), None)


BASH = _bash()


def put(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture
def world(tmp_path):
    up = tmp_path / "up"
    put(up / "skills" / "INDEX.md", "index\n")
    for a in (["init", "-q", "-b", "master"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", *a], cwd=up, check=True)
    home = tmp_path / "home"
    home.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), PAIR_AGENT_SKILLS_URL=str(up), PYTHONUTF8="1")
    return home, env


def run(kind, env, *args):
    if kind == "bat" and os.name != "nt":
        pytest.skip("Windows だけ")
    if kind == "sh" and not (BASH and Path(BASH).is_file()):
        pytest.skip("bash が無い")
    cmd = ["cmd", "/c", str(ROOT / "install.bat")] if kind == "bat" else [BASH, str(ROOT / "install.sh")]
    r = subprocess.run([*cmd, *args], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, r.stdout + r.stderr


def snap(home):
    return {str(p.relative_to(home)): p.read_bytes() for p in home.rglob("*") if p.is_file() and ".git" not in p.parts}


@pytest.mark.parametrize("kind", ["bat", "sh"])
def test_old_layout_becomes_new_and_second_run_changes_nothing(world, kind):
    home, env = world
    put(home / ".claude/CLAUDE.md", "# Pair Agent\nold\n")
    put(home / ".claude/rules/gui-first.md", "old rule\n")
    put(home / ".claude/rules/mine.md", "mine\n")
    put(home / ".claude/skills/sprint-lifecycle/SKILL.md", "old\n")
    put(home / ".claude/pair-agent/skills/local-only.md", "local\n")
    put(home / ".claude/settings.json", json.dumps({"model": "keep"}))
    put(home / ".gemini/config/GEMINI.md", "old\n")
    put(home / ".gemini/config/pair-agent/skills/copy.md", "copy\n")

    code, out = run(kind, env)
    assert code == 0, out
    new = (ROOT / "home-claude/CLAUDE.md").read_text(encoding="utf-8")
    assert (home / ".claude/CLAUDE.md").read_text(encoding="utf-8") == new
    assert (home / ".gemini/GEMINI.md").read_text(encoding="utf-8") == new
    assert (home / ".claude/skills/learn/SKILL.md").is_file() and (home / ".gemini/config/skills/learn/SKILL.md").is_file()
    for gone in (".claude/rules/gui-first.md", ".claude/skills/sprint-lifecycle", ".gemini/config/GEMINI.md"):
        assert not (home / gone).exists(), gone
    assert (home / ".claude/rules/mine.md").is_file()
    assert (home / ".claude/pair-agent/skills/local-only.md").is_file(), "この PC にだけあるファイルを残す"
    assert (home / ".gemini/config/pair-agent/skills/INDEX.md").is_file(), "Antigravity からも同じ場所が見える"
    s = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
    assert s["model"] == "keep" and "agent_watch_reminder.py" in json.dumps(s["hooks"])
    kept = [p.name for p in (home / ".claude/backups/pair-agent").rglob("*") if p.is_file()]
    assert {"CLAUDE.md", "gui-first.md", "copy.md"} <= set(kept)

    before = snap(home)
    code, out = run(kind, env)
    assert code == 0, out
    assert snap(home) == before
    assert run(kind, env, "--check")[0] == 0


def test_edit_in_the_destination_is_reported_and_kept(world):
    home, env = world
    kind = "bat" if os.name == "nt" else "sh"
    assert run(kind, env)[0] == 0
    put(home / ".claude/CLAUDE.md", "edited here\n")
    assert run(kind, env, "--check")[0] == 1
    code, out = run(kind, env)
    assert code == 0 and "配布先で直されていた" in out
    assert any(p.read_text(encoding="utf-8") == "edited here\n" for p in (home / ".claude/backups").rglob("CLAUDE.md"))


def test_unreachable_learning_repository_is_a_failure(world):
    home, env = world
    env["PAIR_AGENT_SKILLS_URL"] = str(home / "none")
    code, out = run("bat" if os.name == "nt" else "sh", env)
    assert code == 1, out
    assert (home / ".claude/CLAUDE.md").is_file(), "規則は届く"


def test_source_is_within_limits_and_identical():
    c, g = ((ROOT / "home-claude" / n).read_text(encoding="utf-8") for n in ("CLAUDE.md", "GEMINI.md"))
    assert c == g
    assert len(c) <= 4000 and len(c.encode("utf-8")) <= 24000
