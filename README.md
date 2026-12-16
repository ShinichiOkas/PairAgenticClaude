# Pair Agent for Claude Code & Google Antigravity

Claude Code と Google Antigravity を、どのプロジェクトでも同じ規則で動かすための設定一式。

## どこに何があるか

| 場所 | 役割 | 直し方 |
|---|---|---|
| このリポジトリの `home-claude/` | 全体の規則（`CLAUDE.md`＝`GEMINI.md`）・共通スキル `learn`・フックの正 | ここを直して `install.bat` |
| [pair-agent-skills](https://github.com/ShinichiOkas/pair-agent-skills)＝`~/.claude/pair-agent/` | 師匠の判断基準（`skills/INDEX.md`）・ビジョン・原文と経緯（`reference/`）の正 | `~/.claude/pair-agent/` で直して commit・push |
| `~/.claude/`・`~/.gemini/` | 配布先 | 直接直さない |
| 各プロジェクト | そのプロジェクトだけの事実と規則。`CLAUDE.md` と `GEMINI.md` は同じ内容 | そのプロジェクトで直す |

配る方法は `install` だけ。流れは `home-claude/` → `install` → `~/.claude/`・`~/.gemini/` の一方向。

## インストールと更新

Windows は `install.bat`、macOS・Linux は `./install.sh`。`git pull` のたびに流す。何度流してもよい。

| コマンド | 動き |
|---|---|
| `install.bat` | 配る。`pair-agent-skills` も clone または pull する |
| `install.bat --check` | 配布元との差を調べるだけ。差があれば終了コード 1 |
| `install.bat --project` | 今のフォルダの `GEMINI.md` を `CLAUDE.md` と同じ内容にする |
| `install.bat --uninstall` | 配った物を外す。`~/.claude/pair-agent/` は残す |

- 上書き・取り外しの前の中身は `~/.claude/backups/pair-agent/<日時>/` に残る。
- 廃止した物は `home-claude/retired.txt` に書くと、次の install で各 PC から外れる。
- `~/.claude/settings.json` にはフックの項目を足すだけで、ほかには触らない。

### Antigravity への配り方

- 全体の規則は `~/.gemini/GEMINI.md` だけに置く。IDE 版は `~/.gemini/config/GEMINI.md` を読まず、App と CLI は両方読むため。
- 規則のファイルは 24,000 バイトで切り捨てられる。全体は 4,000 字、プロジェクトは 8,000 字までにする。
- `~/.gemini/config/pair-agent` は `~/.claude/pair-agent` へのリンク。

出典: [Rules](https://antigravity.google/docs/rules-workflows)・[Skills](https://antigravity.google/docs/skills)（2026-12-16 確認）

## 規則を増やす・直す

`learn` スキルに従う。既存の行を直すか置き換え、並べて足さない。

## ほかのフォルダ

| フォルダ | 中身 |
|---|---|
| `models/`・`skills/`・`.claude/`・`.agents/` | 成果物の依存関係からサブエージェントを動かす仕組み。全体の規則とは別の物で、使うプロジェクトだけが下の手順で入れる |
| `tools/`・`tests/` | 道具と試験（`python -m pytest tests`） |
| `retired/` | 2026-12-16 に使うのをやめた物（スプリントの進行・旧スキル・旧規則・管理アプリ pamgr） |

---

## 成果物の依存関係でサブエージェントを動かす（使うプロジェクトだけ）

`AgentRoleDesign` の検討成果を取り込み、Claude Code と Google Antigravity (Gemini) の両方で、成果物因果定義（`.mk`）に基づくサブエージェント群を動作させることができます。

### 主エージェントとサブエージェントの役割分担

- **主エージェント（Pair Agent: 親）**: 師匠（ユーザー）との対話窓口。スプリントを管理し、方針・設計の判断（人間ゲート H1・H2）で推奨つきの確認を求めます。H3（検収）では止めません。
- **サブエージェント（役割エージェント: 子）**: 成果物因果グラフの単一 target に責任を負います。`deps` のみを読み、`blocks`（遮断対象）を見ずに作業し、事後条件を満たして REPORT を返します。主エージェントの対話規範はサブエージェントには適用されません。

### 1. マルチエージェント書式の一括出力 (`emit_agents.py`)

プロジェクト内の `models/*.mk` から、Claude Code および Google Antigravity の双方に対応したエージェント定義・スキルカタログ・ワークフロー定義を一括生成します。

```bash
# カレントディレクトリに全モデル（Claude & Gemini）を出力
python tools/emit_agents.py

# 特定モデルのみ Gemini 向けに出力
python tools/emit_agents.py models/waterfall-core.mk --target=gemini

# ユーザー環境にグローバル配備
python tools/emit_agents.py --dest=global

# 導入先プロジェクトに出力し、遮断フックを .claude/settings.local.json に登録
python tools/emit_agents.py --dest=path/to/your-project --register-hook
```

> [!IMPORTANT]
> 遮断フック `deny_read.py` は Claude Code の settings に登録されて初めて動きます。
> `--register-hook` を付けない場合、未登録なら警告と登録用 JSON を表示するだけです（設定は書き換えません）。

### 2. 成果物 DAG ワークフローの実行

**Claude Code**: `.claude/workflows/<model>.js` を Workflow として走らせます（`/<model>`）。

```json
{ "root": ".", "stopAtGate": true }
```

- args の `stopAtGate` を省くと、方針判断のゲート（H1・H2）で**止まらず**未決ゲートの一覧を返すだけになります。Pair Agent では `true` を渡してください（H3 は `true` でも止まりません）。
- **起動の2条件 (P-53)**: 必須 dep が揃っているか、かつ deps が target より新しいか判定
- **人間ゲート**: `gate: H1`・`H2` が指定された成果物で停止し、師匠の判断を仰ぐ（`H3` 検収では止めない：確かめは受入の役が自分で通し、師匠の検収は閉じた状態で長く使って OK を出す）

**起動判定の確認** (`run_workflow.py`): サブエージェントは起動しません。どの段が走るかを見るだけです。

```bash
python tools/run_workflow.py waterfall-core --root=. --dry-run
```

詳細な仕様と運用方法は [docs/multi-agent-guide.md](docs/multi-agent-guide.md) を参照してください。
