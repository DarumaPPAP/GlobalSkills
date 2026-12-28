# Hash設計の技術知識

2026-12-11〜14の文献調査に基づく設計資料。採用事例は実装可能性の根拠であり、個別案件における速度・容量・品質の改善を実測した結果ではない。

## 用途と選択肢

| 目的 | 技術 | 適用条件・制約 |
| --- | --- | --- |
| 完全一致検索・集合・結合 | HashMap、HashSet、Hash Join、Hash Index | 平均定数時間の検索には良好な分布等が必要。衝突時は元Keyを比較する。連続整数IDは配列、順序・範囲検索はソート済み配列やB-Tree等も比較する。 |
| 重複保存の排除 | Content Addressable Storage（CAS） | 内容から安定したDigestを作る。不変データの共有に適する。論理ID・参照関係と内容IDを区別する。 |
| 再処理の省略 | Memoization、Incremental Processing、Action Cache | 同一入力条件で再利用可能な処理に適する。入力Keyと出力Digestは別の責務。 |
| 階層的差分検出 | Merkle Tree / DAG | 子のDigestから親を構成する。既存Digestを維持できる場合に局所的な更新や比較に有効。順序・構造の意味も必要に応じて含める。 |
| 部分保存・転送 | Content Defined Chunking（CDC） | Rolling Hash等で内容依存の境界を決め、別の内容DigestでChunkを識別する。挿入・削除時の再利用に有効。圧縮済みデータや小さいデータでは効果が乏しいことがある。 |
| 不要な検索の排除 | Bloom Filter | 正しく構築・更新された通常のFilterの陰性で実検索を省略。陽性は候補であり確定ではない。削除が必要なら対応方式を選ぶ。 |
| 分散配置 | Consistent Hashing、Rendezvous Hashing | ノードの増減に伴う再配置を抑える。Keyの分布と負荷の分布は異なり、Hot Keyの対策が別途必要になる場合がある。 |
| 近似集計 | HyperLogLog | ユニーク件数を省メモリで推定する。厳密な件数・要素列挙には不適。 |
| 類似性検索 | SimHash、MinHash、Perceptual Hash | 近似重複の候補を求める。距離・閾値と誤検出・見逃しを評価する。通常の暗号学的Hashは類似性を保存しない。 |
| 空間検索 | Spatial Hashing | 空間セルをKeyに近傍候補を絞る。セルサイズ、密度、移動更新コストに依存し、実際の距離や交差判定は別途必要。 |
| 整合性・認証 | SHA-256、HMAC、署名、CRC | 信頼済みDigestとの照合は内容の検証。攻撃者がDigestも変更できる場合はHash単体で真正性を保証できない。CRCは偶発的誤り検出用。 |
| パスワード保存 | Argon2id等のPassword KDF | Saltと適切なコスト設定を使用し、最新のセキュリティ指針に従う。高速な汎用Hashは代用不可。 |

## Hash関数・識別子の契約

- xxHash等の非暗号学的Hashは信頼できる入力の高速な分類・比較候補に使用できる。悪意ある衝突への耐性が必要なら用途に適した暗号学的方式を選ぶ。
- 永続化・システム間共有ではAlgorithm、Encoding、必要に応じてSchema/Versionを固定する。実行環境依存のHashCodeやRuntime IDを永続識別子に流用しない。
- 一様独立なb-bit Hashにn個の異なる入力を与える場合、1回以上の衝突確率は近似的に 1 − exp(−n(n−1)/2^(b+1))。100万件では32bitはほぼ100%、64bitは約2.71×10^-8（確率）。非一様分布・攻撃入力にはこのモデルを適用しない。衝突対策は要求する正確性と脅威モデルから決める。
- Hashの一致は一般に元データの数学的な同一性の証明ではない。厳密な同一性が必要なら元データ比較等を行う。Hashを匿名化・暗号化と混同しない。

## Cache Keyの設計

入力内容、依存関係、処理設定、結果を変えるAlgorithm・ToolのVersion、必要な外部状態を識別する。無関係な情報は含めず、曖昧な連結を避け、正規化は意味的な同一性が確定している場合だけ行う。依存関係や非決定性を識別できず正しい再利用を保証できない処理は、その条件でCacheを使わない。

出力Digestは成果物の内容を識別する。入力Keyの一致や出力Digestの検証は、成果物が仕様を満たすことや過去の検証が現在も有効であることの証明ではない。

## コスト判断

Hash適用後の総コストは、入力読取・Hash計算・Index/Cache検索・Hit時の復元/転送・Miss時の本処理/保存・維持管理で比較する。Hash生成は通常入力長に比例する。大量でも一度きりの軽い走査、頻繁な全件更新、低Hit率、メモリ局所性の悪化、衝突・再Hash・I/Oによって逆効果になる。GPUもランダムアクセス、Atomic競合、占有率等の実測が必要。

## 根拠（一次資料・開発元資料）

- [Bazel Remote Caching](https://bazel.build/remote/caching)：Action CacheとCAS、入力・環境の漏れによる誤再利用。
- [Bazel Distributed Builds](https://bazel.build/basics/distributed-builds)：再現性と転送コストの条件。
- [Git Objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)：内容アドレスによるObject管理とTree。
- [restic CDC](https://restic.net/blog/2015-09-12/restic-foundation1-cdc/)：Rolling FingerprintとChunk Digestの分離。
- [PostgreSQL Hash Indexes](https://www.postgresql.org/docs/current/hash-index.html)：等値検索と偏った分布の制約。
- [Abseil Containers](https://abseil.io/docs/cpp/guides/container)：Hash Tableの負荷率、メモリ、再Hashによる無効化。
- [RocksDB Bloom Filter](https://github.com/facebook/rocksdb/wiki/RocksDB-Bloom-Filter/343f24d064bcb48deb8140305e7329d380dd8741)：SSTの不要検索の削減。
- [Redis HyperLogLog](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)：近似ユニーク件数。
- [NVIDIA GPU Hash Maps](https://developer.nvidia.com/blog/maximizing-performance-with-massively-parallel-hash-maps-on-gpus/)：メモリアクセスと並列Hash Table。
- [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)：Password KDFの選択。

具体的なAPI・実装・Version依存仕様は使用する環境で確認する。案件ごとの性能改善率・固定閾値は本資料から導かない。
