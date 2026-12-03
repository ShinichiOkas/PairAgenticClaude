"""UserPromptSubmit フック: 毎ターンの冒頭に「実時間を減らす案を検討せよ」を主エージェントへ知らせる。

師匠の規範（2026-12-03・全プロジェクト・全セッション）:
  「常にどうやったら実時間をあとわずかでも減らせるのか？を判断基準にしないとダメ」
  「いつでもそのように検討しろとルールに書いたよな？何故守らない」
文面の規則だけでは忘れるので、毎ターンの冒頭に機械で差し込む。
知らせるだけで、何も止めない・何も断らない。失敗しても黙って終わる。
"""
import json
import os
import sys
import time

# 師匠の指示（2026-12-03）: ルール徹底のリマインダーは 1 時間に 1 回（毎ターンは出さない）。
INTERVAL_S = 3600


def _due(session_id: str) -> bool:
    """このセッションで前回出してから 1 時間たっていれば True（印を更新する）。失敗したら True（出す側へ倒す）。"""
    try:
        d = os.path.join(os.path.expanduser("~"), ".claude", "hooks", ".state")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "wall_clock-" + "".join(c for c in (session_id or "x") if c.isalnum() or c in "-_") + ".txt")
        now = time.time()
        try:
            last = float(open(p, encoding="utf-8").read().strip())
        except Exception:
            last = 0.0
        if now - last < INTERVAL_S:
            return False
        with open(p, "w", encoding="utf-8") as f:
            f.write(str(now))
    except Exception:
        pass
    return True


MSG = (
    "【師匠の絶対規範・全セッション】最も希少な資源は実時間。このターンの判断の前に必ず問う: "
    "『どうすれば実時間をあとわずかでも減らせるか』。待つ/切り替え/並列化/競合 I/O の排除/省ける段階/"
    "完成済み中間物の再利用を、実測ペース(2 点)の数字で比べ、減る案があれば即実行する。"
    "検討した結果(案と数字)は自分の判断に使い、師匠へは求められた時だけ出す(聞かれたことだけ答える)。"
    "時刻を聞かれたら全体の完了時刻を 1 つ答える。部分の時刻に『完了』を使わない。"
)


def main() -> None:
    sid = ""
    try:
        sid = str(json.load(sys.stdin).get("session_id", ""))
    except Exception:
        pass
    if not _due(sid):
        return
    out ={"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": MSG}}
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
