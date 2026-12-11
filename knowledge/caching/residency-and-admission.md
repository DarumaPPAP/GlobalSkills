# 格納と削除（Admission / Eviction）

根拠：[初回実験](experiment-2026-12-11.md) UC-06〜08。処理時間はトレース全体の中央値。

## No Cacheを含めた容量制約の比較（UC-06）

512キー・4,096要求・生成反復数32。Hot・容量32ではNoCache 146.65 µs、LRU 265.40 µs、LFU 896.65 µs、SIEVE 194.75 µs、S3FIFO 270.65 µs。SIEVEのHit 3,469/4,096（84.7%）でも再計算が速い。Hot・容量256ではNoCache 119.85 µs、LRU 99.50 µs、SIEVE 49.45 µs、S3FIFO 55.70 µs。SIEVEはNoCache比2.42倍、LRU比2.01倍高速。6条件のうちNoCacheが4、SIEVEが2で最速。

**判断:** まず容量、局所性、再取得コストを検証し、管理コストを増やす根拠がある場合だけPolicyを複雑化する。HitごとのLRU順序変更を減らすSIEVEは比較候補。LFUは線形victim探索、S3FIFOは研究用実装であり、最適化済み実装・論文との一般的な性能順位ではない。

## Size/Cost-aware（UC-07）

256キー・2,048要求・1〜32 KiBの異なるPayloadと生成コスト。LRU/CostAwareの中央値（µs）：

| 条件 | LRU | CostAware |
|---|---:|---:|
| uniform-cost / 256 KiB | 2167.50 | 2641.10 |
| hot-cost / 256 KiB | 391.45 | 443.40 |
| scan-cost / 128 KiB | 1216.30 | 1237.65 |
| phase-cost / 512 KiB | 411.80 | 602.95 |
| small-budget / 64 KiB | 1013.05 | 869.85 |

64 KiB条件ではCostAwareがLRUより約1.16倍高速、他4条件ではLRUが速い。CostAwareは居住中の頻度×生成反復数/容量でvictimを選ぶ線形探索の独自ヒューリスティックであり、GreedyDual-Sizeの実装ではない。条件間のアクセス分布等も異なるため、容量だけによる逆転と断定しない。

**判断:** 再取得コスト・サイズに偏りがあり容量が厳しい場合に候補とする。object hit、byte hit、回避計算、実時間、管理情報を含むメモリ量を分けて測る。値の重要度を厳密に推定すること自体のコストも評価する。今回の容量制約はPayloadのみ。

## Missと格納を分ける（UC-08）

512キー・4,096要求。scan-mixed・容量64ではLRUのHit 1,296、TinyLFULRU 2,257だが、NoCache 107.50 µs、LRU 207.00 µs、TinyLFULRU 400.45 µs。Hot-smallではSecondAccessLRU 95.20 µs、NoCache 106.95 µs、TinyLFULRU 320.20 µs。Hot-largeではLRU 87.60 µs、NoCache 107.90 µs、SecondAccessLRU 93.55 µs。

**判断:** 一度きりの要求が多い場合はMiss結果を返すことと保持することを分離できる。Hit改善、Eviction削減、Allocation削減が実時間の改善を保証しない。SecondAccessは全履歴HashSetを維持するためメタデータが無制限になり得る。TinyLFULRUは4行Sketchと線形の定期減衰を用いる参照実装で、W-TinyLFUではない。高度なAdmissionを採用する前に実際の再取得コストとアクセスTraceで比較する。
