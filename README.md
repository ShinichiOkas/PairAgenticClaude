# Pair Agent for Claude Code & Google Antigravity

AIは何も知らない新入りとして始まり、師匠（あなた）が少しずつ任せながら育てていく  
――従来のAIエージェントとはまったく異なる前提で動く、エージェント用設定一式。

## 概要

Pair Agentは、`CLAUDE.md` / `GEMINI.md`・Skills・Rulesを組み合わせて、  
Claude Code や Google Antigravity (Gemini) の上に「徒弟制度」と「成果物因果マルチエージェント」を実現するものです。

### ファイル配置の設計思想

| 何を | どこに | 備考 |
|------|--------|------|
| Pair Agentの振る舞い定義 | `~/.claude/` または `~/.gemini/config/` | どのプロジェクトでもPair Agentとして動く |
| 師匠の判断基準・用語・好み | `~/.../pair-agent/skills/` | ペア固有の長期資産。プロジェクトを跨ぐ |
| ビジョン記録 | `~/.../pair-agent/vision/` | 師匠の思考パターン。プロジェクトを跨ぐ |
| 叱責・修正記録（2026-12-15 廃止・過去分のみ） | `~/.../pair-agent/corrections/` | 境界線はペア固有 |
| プロジェクト初期化テンプレート | `~/.../pair-agent/template/` | `project-init` スキルが使用。リポジトリ不要 |
| 合意ドキュメント | `<project>/.pair-agent/agreements/` | スプリントはプロジェクトに紐づく |
| 現在地（スプリント状態） | `<project>/.pair-agent/current/<鍵>-*.json` | 作業ツリーごとのポインタ（鍵はホスト名+パスのSHA-1先頭8桁） |
| スプリント履歴 | `<project>/.pair-agent/sprints/<sprint_id>.json` | 経過（生きているものも閉じたものも同じ場所） |
| プロジェクト固有Skill | `<project>/.pair-agent/skills/` | そのプロジェクトだけの技術知見 (Claude用) |
| プロジェクト固有Skill | `<project>/.agents/skills/` | そのプロジェクトだけの技術知見 (Antigravity用) |
| サブエージェント定義 | `.claude/agents/` / `.agents/agents/` | 特化役割エージェント仕様書 |
| ワークフロー定義 | `.claude/workflows/` / `.agents/workflows/` | 成果物DAG台本 (JS / JSON) |

## インストール

### macOS / Linux  
```bash  
chmod +x install.sh  
./install.sh
```

### Windows  
```batch
.\install.bat
```

ペア固有の資産（Skill・叱責記録・ビジョン）の正は GitHub の `ShinichiOkas/pair-agent-skills`（このリポジトリの submodule `external/pair-agent-skills`）です。`install.sh`・`install.bat` が `git submodule update --init external/pair-agent-skills` で取得し、`tools/sync_pair_assets.py` が `skills/*.md`・`corrections/*.md`・`vision/*.md` を `~/.claude/pair-agent/` と `~/.gemini/config/pair-agent/` の同名フォルダへ、`GOVERNANCE.md` を `pair-agent/GOVERNANCE.md` へ**足します**（`archive/`・`skill-library/` などは配りません）。写し先の既存ファイルは消さず・減らしません:

- 写し先に無いファイル → 写す。同じ内容（改行の違いは無視）→ 何もしない。2 回目の実行は変化なし
- 内容が違うファイルは、写し先の中身が上流の履歴にある過去の版と一致するとき（上流の古い写し）だけ新しい版へ更新する。その PC で直した版・ローカルにだけある版は触らず、実行の出力に名前を出す（取り込みたければ手で比べて直す）
- submodule を取れず中身も無いとき、install は残りの手順を終えたうえで終了コード 1 を返す（Skill が届かなかったことが分かる）
- 上流の作業ツリーでブランチに乗っている `external/pair-agent-skills`（編集用の checkout）は、`submodule update` で動かさずそのまま使う

`git pull` のあとは、各 PC で `install.sh`／`install.bat` をもう一度走らせると、上流に増えた Skill が届きます。

既存の `CLAUDE.md` がある場合はバックアップを作成し、Antigravity用に `GEMINI.md` も作成します。

Claude Code のフック（`home-claude/hooks/*.py`）は `~/.claude/hooks/` へ写します（Antigravity には Claude Code のフックが無いので配りません）。
`settings.json` は丸ごとは写しません（PC ごとの許可・モデル・鍵があるため）。`tools/merge_claude_hooks.py` が、雛形 `home-claude/settings-hooks.json` の項目を各 PC の `~/.claude/settings.json` の `hooks` へ**足すだけ**です（同じスクリプトを呼ぶ項目があれば足さない・ほかのキーに触らない・JSON が壊れていれば書かずに知らせる・初回は `settings.json.pair-agent-backup` を残す）。python が見つからない PC では警告だけ出して続行するので、そのときは雛形を手で足してください。`python` が無い Mac・Linux でも動くよう、フックの command は `python … || python3 …` の形です。

## **プロジェクトへの導入**

> [!NOTE]
> **プロジェクトへの導入は自動化されています。**  
> インストール後に既存プロジェクトでエージェントを起動すると、`.pair-agent/` が存在しない場合に
> `project-init` スキルが自動的に初期化を提案します。

手動で初期化したい場合:

#### macOS / Linux
```bash
cd your-project  
path/to/PairAgenticClaude/install.sh --project
```

#### Windows
```batch
cd your-project
path\to\PairAgenticClaude\install.bat --project
```

## **使い方**

インストール後、いつも通り `claude` または `gemini` / `antigravity` を起動するだけです。  
Pair Agentが自動的に有効になります。

### **最初のセッション**

- **空ディレクトリ**: 「何を作りたいですか？」と聞かれます。
- **既存プロジェクト（`.pair-agent/` なし）**: 作業ディレクトリの初期化を自動的に提案します。
- **既存プロジェクト（`.pair-agent/` あり）**: 進行中のスプリントがあれば状態を報告します。

### **スプリントの流れ**

1. **協議フェーズ**: ゴールを伝える → 合意ドキュメントを共同起草し、適用するプロセスモデル（`.mk`）を選定
2. **合意フェーズ**: 完了条件・スコープ・成果物因果を確認し合意
3. **実行フェーズ**: マルチエージェント台本を駆動、またはサブエージェントに委譲（方針・設計の判断〈H1・H2〉は推奨つきで確認。確かめは AI が自分で通す）
4. **振り返りフェーズ**: Skill（新規・更新・昇格）の自動登録と事後報告（問いかけない・応答を待たない。師匠は事後に取り消せる。ビジョンの問いかけはしない）

---

## **マルチエージェント／サブエージェント協調**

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

---

## **育て方**

* ルールを宣言する → 即座にconfirmed Skillとして記録される  
* 叱る・修正する → その場で同じことが起きない仕組み（道具・門・規則の文面）が直される（叱責の記録は 2026-12-15 に廃止。師匠の原文 「叱責記録やめようか、記録するだけで何も改善しないじゃん」）  
* 振り返り（スキル確認）が自動で走る → 師匠の原文の宣言に裏付けられた候補は confirmed、AI の観測だけの候補は forming で自動登録され、事後に報告される（師匠は取り消せる）  

## **アンインストール**

```bash
./install.sh --uninstall
```
```batch
.\install.bat --uninstall
```
※ `pair-agent/` 配下に蓄積された学習データ（skills, vision, corrections）は保護されます。
