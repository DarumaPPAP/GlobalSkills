# Rule Context — 規約本文の直接供給（比較検証用）

STARFALLの原因調査報告（2026-12-14）では、規約取得後にAgent自身が見出し等へ出力を絞り、設計条件・Review条件がモデル側に渡らなかった。本ツールは選択済み文書の取得・展開だけを決定論的にする。規約の選択、採用状態、設計・実装・Reviewの合否は変更しない。全KBを読み込む仕組みではない。

## 実行契約

Python 3とGitを使用。許可されたローカルGitリポジトリ、完全なcommit SHA、選択済みMarkdown相対パスを指定する。Git blobからUTF-8原文を読み、各文書のバイト数・SHA-256と開始/終了境界、全体のSHA-256を出力する。要約、抜粋、検索、件数制限、ネットワーク取得、ファイル変更は行わない。欠落・不正な入力・読取失敗は終了コード非0とし、途中のContextを返さない。出力済みは適用済み・理解済みを意味しない。

通常出力:

```powershell
python tools/rule_context.py --repo 'D:/Knowledge/UnityKB' --revision 0aae3689a319194145e6d76d20d9939500ef570b development/README.md development/engineering-design-principles.md development/architecture-decision-policy.md development/review-checklist.md
```

## Codex実験（Windows、プロジェクト限定）

Codex CLI 0.177.1の公開SourceでSessionStartのJSON出力、command hookの `additionalContextLimit: 0`、`onFailure: block`、`startup` matcherを確認した。実際のDesktopでの動作は未検証。

- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/hooks/src/events/session_start.rs
- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/hooks/src/schema.rs
- https://github.com/openai/codex/blob/rust-v0.177.1/codex-rs/protocol/src/hooks.rs

実験対象の新規プロジェクトの `.codex/hooks.json` に次の設定を追加する（既存の設定があれば上書きせず統合する）。スクリプトをプロジェクトの `.codex/rule_context.py` に置き、プロジェクトルートで新規セッションを起動する。Python・Git・UnityKBの実在するパスと指定commitのローカル保有を事前確認する。ローカルに存在しなければユーザー承認済みの手順で取得し、別Revisionに置換しない。

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup",
        "hooks": [
          {
            "type": "command",
            "command": "python .codex/rule_context.py --repo D:/Knowledge/UnityKB --revision 0aae3689a319194145e6d76d20d9939500ef570b --hook development/README.md development/engineering-design-principles.md development/architecture-decision-policy.md development/review-checklist.md",
            "additionalContextLimit": 0,
            "onFailure": "block"
          }
        ]
      }
    ]
  }
}
```

この例は過去実験で主な情報欠落が報告された4資料だけを追加供給する。他の規約の取得・適用は既存経路のままとする。別案件では適用索引から必要な文書を選択し、確認済みRevisionを指定する。設定をグローバル化しない。Hookを信頼するかはユーザーが内容を確認して判断する。既存の権限・Sandbox・承認設定を緩和しない。未信頼、無効、未発火のHookはブロックを保証しないため、実験前に有効性を確認する。

## 検証

```bash
python -m unittest discover -s tools -p test_rule_context.py -v
```

単体検証は実Gitリポジトリを一時作成し、固定Revision、CRLF/UTF-8、長文、SHA-256、決定性、Hook JSONの原文保持と異常系を確認する。実Agent比較では同じ開始状態・プロンプト・Codex Version・Model・Reasoning Effort・規約Revision・その他のHarnessを固定する。過去の実験は参考Baselineとし、新たな対照試行も行う。改善群のみ上記Hookを有効にする。HookはContextの供給経路・メッセージ位置を変えるため、効果を本文量だけに帰属させない。

Rolloutに記録された追加Contextを通常出力の全文と照合し、全4資料の原文と終了境界が存在することを確認する。Hookがスキップされた試行、出力が欠落した試行は改善群の有効試行としない。注入確認後、規約に基づく事前設計判断・最終Sourceの意味的Review、設計欠陥、機能品質、Token、時間を比較する。機能検証と設計適合を独立採点する。実Agent比較と採用判定は未実施。本ツールはモデルの読解・遵守、将来のCompaction後の保持、Goal完了制御まで保証しない。
