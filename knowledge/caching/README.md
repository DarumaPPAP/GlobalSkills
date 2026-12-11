# キャッシュと処理の再利用

## 設計判断の入口

キャッシュを作ること自体ではなく、再検索・再計算・再生成・再取得のどれを省く必要があるかを特定する。回避できる仕事と、Key生成、Lookup、Invalidation、同期、メモリ、I/O、Policy管理の追加コストを比較する。No Cacheや単純な標準機能をBaselineに含める。

| 問題 | 最初に検討する候補 | 参照 |
|---|---|---|
| 同じデータを繰り返し探す | Index、Dictionary、既存の検索構造 | [再利用と無効化](reuse-and-invalidation.md) |
| 同じ入力から高価な結果を生成する | Memoization、事前計算、Artifact Cache | [再利用と無効化](reuse-and-invalidation.md) |
| 一部の入力だけ変化する | Dirty Flag、Version、依存関係、Output Pruning | [再利用と無効化](reuse-and-invalidation.md) |
| 容量制約、Scan汚染、異なる再取得コスト | No Cache、FIFO、LRU、SIEVE、Admission、Cost-aware | [格納と削除](residency-and-admission.md) |
| 同じ要求の重複実行、共有Lock競合、先読み | Single-flight、Sharding、軽量Policy、Prefetch | [並列処理と先読み](concurrency-and-prefetch.md) |
| Allocation、メモリ階層、Layoutの負荷 | ArrayPool、Paging、Memory/Disk、SoA | [メモリとI/O](memory-and-io.md) |

## 研究状態

[2026-12-11の初回実験](experiment-2026-12-11.md)では14 Use Case・71条件・241比較を実施。実験の観測から選定時の確認事項を抽出した。いずれも参考知識であり、独立査読、本番採用、複数Hardware・Seedでの再現を済ませたものではない。

次の検証は既存241比較を無条件に再実行するのではなく、対象製品の実Workload、損益分岐点、比較方式の実装品質など、判断に不足する証拠を追加する。
