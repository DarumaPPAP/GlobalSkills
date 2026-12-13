# Rule Context — 共通台帳による規約本文の供給

STARFALLの原因調査報告（2026-12-14）では、規約取得後にAgent自身が見出し等へ出力を絞り、設計条件・Review条件がモデル側に渡らなかった。固定Revisionから原文を展開する既存の `rule_context.py` を維持し、Projectごとの配置を不要にする。

## 責務と適用範囲

- `rule-context-index.json`: 参照先Repository、適用範囲、既存の入口、確認済みローカル配置。個別規約のPathは既存のRepository索引から解決する。登録だけで規約が適用されたことにはならない。
- `rule_context.py`: 指定したMarkdownを固定Git commitから無加工展開し、文書のバイト数・SHA-256・境界と全体のSHA-256を出力する。既存CLIは互換のまま。
- `rule_context_index.py`: 台帳、Revision、既存索引、SessionStartのcwdから供給対象を決定する。明示選択したMarkdownの取得も可能。

自動供給はUnity Project（Assets、Packages/manifest.json、ProjectSettings/ProjectVersion.txtが揃う現在ディレクトリまたは祖先）に限定する。SessionStartは依頼文を受け取る前に発火するため、自然言語による作業種別の推測はしない。通常はUnityKBのAGENTS.md・development/README.mdと、索引の設計原則・Architecture判断・共通レビューChecklistのリンク先3資料を供給する。実際の適用範囲は既存規約に従う。局所変更に追加のArchitecture Gateは要求しない。詳細なCoding/Rendering/Domain資料は作業内容に応じ既存索引から選択する。他の6 Repositoryは参照台帳として登録し、自動供給はしない。Unity外のC#作業やUnity以外の資料は既存参照経路を維持する。

## 導入（Windows、初回のみ）

Python 3とGit、ローカルUnityKB、Codex CLI 0.177.1相当のHook対応環境が必要。Codexを終了して、GlobalSkillsのルートから実行する。

```powershell
python tools/rule_context_index.py --install --unity-kb "D:/Knowledge/UnityKB"
```

`CODEX_HOME` が設定されていればその場所、未設定ならホームの `.codex` に導入する。実効CODEX_HOMEが異なる場合は `--codex-home` で指定する。`scripts/rule_context.py`・`scripts/rule_context_index.py`、`rule-context-index.json`、`hooks.json` を共通管理する。既存の台帳設定・他のHook・Global AGENTS.mdは維持する。台帳が既にある場合は上書き更新せず、`--unity-kb` で指定された配置先だけ変更する。同じHookを重複登録しない。既存hooks.jsonの初回変更前のバックアップは `hooks.json.rule-context.bak`。同名の管理対象Hookが曖昧な場合は停止する。

既存のProject別実験Hookを使っていた場合は、二重供給を避けるため、そのHookだけ無効化する。Codexを開き、`/hooks` 等の利用可能なUIで `Rule Context (global)` の定義と信頼状態を確認し、ユーザー自身が承認する。config.toml側の既存Hookも確認する。信頼・権限・Sandbox・承認設定をスクリプトが変更することはない。Hookが無効・未信頼・未発火の場合は供給を保証しない。

通常モードは選択したRepositoryのリモートmainを照会して完全なcommit SHAに固定する。ローカルにcommitが存在しない場合だけGit objectをfetchする。Clone、Pull、Checkout、作業ツリー更新、pushは行わない。取得失敗・索引リンクの欠落や曖昧さは明示し、途中のContextを返さない。設定したHookは失敗時にブロックする。通常のUnity外セッションでは台帳やGitへのアクセスも行わない。ネットワークや認証は許可された既存のGit環境を使用する。

明示選択した文書の通常出力（同じ台帳を利用、Hook外のCLI出力に対するCodex側の表示上限は別途存在し得る）：

```powershell
python tools/rule_context_index.py --source UnityKB development/coding-standards.md
```

他のRepositoryでも、既に許可されたローカルGit配置を台帳の `local_repo` に設定すればMarkdownの明示取得に使用できる。指定しない資料やJSON入口は既存の参照方法を使用する。通常のRevisionはmain、`--revision` で固定SHAも指定可能。Repositoryごとの権限・Version・採用状態は既存規約に従う。

## STARFALL再実験

Codexを終了してから、同じ共通Hookを実験モードへ切り替える。Project直下へのファイル配置は不要。

```powershell
python tools/rule_context_index.py --install --mode experiment --unity-kb "D:/Knowledge/UnityKB"
```

実験モードは前回の固定commit `0aae3689a319194145e6d76d20d9939500ef570b` から前回の4資料（development/README.md、設計原則、Architecture判断、共通レビューChecklist）を同じ順序・同じ原文で出力する。AGENTS.mdの追加供給は行わない。他の規約は既存経路のまま。実験モード中は全Unity Projectの新規セッションに適用されるため、比較終了後に `--install --mode normal` で通常モードへ戻す。固定commitをローカルで確認し、存在しなければ承認済み手順で取得する（実験モードはネットワーク取得しない）。

```powershell
git -C "D:/Knowledge/UnityKB" cat-file -t 0aae3689a319194145e6d76d20d9939500ef570b
```

実験対象Projectルートで、Hookと同じ内容を標準出力で事前確認できる。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
python "$homeDir/scripts/rule_context_index.py" --mode experiment
```

`Documents: 4`、Revision、全BEGIN/END DOCUMENT、END RULE CONTEXTを確認する。Codex側の `additionalContextLimit: 0` はcommand hookの追加Contextをプレビューに置換しない設定。`onFailure: block`、`matcher: startup` を使用する。Codex CLI 0.177.1のSourceで契約を確認済み。Desktopでの動作は未検証。

- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/hooks/src/events/session_start.rs
- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/hooks/src/schema.rs
- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/protocol/src/hooks.rs

モデル、推論設定、Codex Version、初期Project/Asset、制作プロンプト、規約Revision、他のHarnessを固定する。過去の実験は参考Baselineとし、新しい対照試行では今回のHookだけを無効にする。改善群では新規セッションを開始し、実験モードのHookを有効・信頼済みにする。Rolloutに追加Contextが存在し、標準出力と4資料すべての原文・境界が一致することを確認する。Hookがスキップされた試行や本文が欠落した試行は改善群の有効試行としない。Hookは供給経路とメッセージ位置も変えるため、効果を本文量だけに帰属させない。

規約取得・事前設計判断・最終Sourceの意味的Review・設計欠陥・機能品質・Token・時間を比較する。機能検証と規約適合を独立評価する。原文の供給はモデルの理解・遵守・Compaction後の保持・Goal完了制御を保証しない。実Agent比較と採用判断は未実施。

## 検証

```powershell
python -m unittest discover -s tools -p 'test_rule_context*.py' -v
```

固定Revision、長文、CRLF/UTF-8、SHA-256、異常時の部分出力防止に加え、異なる2つのUnity Projectからの共通台帳利用、非Unityの読み込み省略、リモートmain更新と索引リンク先変更への追従、Checkoutの維持、既存Hook/台帳/AGENTS.mdの保持、導入の再実行、実験と通常モードの切り替えを検証する。ローカルテストは一時Git Repositoryを使用し、実運用上のCodex Context注入やAstraの設計品質とは区別する。
