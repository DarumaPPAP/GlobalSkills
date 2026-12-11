# メモリとI/Oの設計

根拠：[初回実験](experiment-2026-12-11.md) UC-11、13、14。

## Allocation、Pooling、Paging（UC-11）

1,024回のバッファ要求、固定サイズ・同時生存8。Allocate 84.35 µs、ArrayPool 73.70 µs、Paged 30.85 µs。平均プロセス割当量は566,459.2 B、29,936 B、67,048 B。ArrayPoolは約94.7%削減。Pagedの事前予約は16,384 B、論理生存量ピークは4,096 B。可変サイズ・同時生存128ではAllocate/ArrayPool/Paged 118.50/114.25/76.90 µs、Paged予約262,144 B、論理生存量144,895 B。

**判断:** 一時Bufferの大量生成に標準Poolをまず比較する。割当削減と常駐量は別指標。貸出サイズ、返却時期、必要に応じた初期化、保持領域を確認する。Pagingは予約・参照間接化・ページ境界とのトレードオフを持つ。今回のPagedは事前確保モデルで連続アリーナの外部断片化を直接測っていない。ArrayPoolの未使用保持領域やMetadataはピーク指標に含まれない。

## Memory/Disk階層（UC-13）

256ファイル・各256 B・1,024要求、MemoryDiskは32件FIFO。uniformではDiskOnly 2593.35 µs、MemoryAll 1113.45 µs、MemoryDisk 2512.65 µs。scanでは1211.95、1286.10、1517.00 µs。hotでは2810.40、1607.90、1619.75 µs。MemoryAllのPayloadは65,536 B、MemoryDiskは8,192 B（管理領域を除く）。scanでMemoryDiskはHit 0/1,024。

**判断:** 全保持、容量制限付き保持、直接読み込みの選択は局所性と容量に依存する。階層を増やしてもHitしない場合はLookup/格納負荷が残る。実験はOSのPage Cacheを利用し得るローカルファイル読み込みで、物理ディスクcold readやネットワークRTT、共有Cacheの効果を測っていない。

## 再計算、Cached Value、SoA（UC-14）

4 pass。65,536件・randomではRecompute 968.25 µs、CachedValue 712.40 µs、SoA 585.70 µs。large-sequentialでは577.70、450.40、466.40 µs。large-hotでは839.00、514.45、586.80 µs。1,024件・sequentialでは18.40、19.95、16.25 µs。65,536件条件の入力・派生Payloadは1,048,576 B、1,572,864 B、524,288 B。

**判断:** 値を保存して再計算を避けるとデータ量が増えることがある。使用しないFieldを読み込むLayoutならSoAも比較する。今回のSoAは不要Fieldをそもそも保持しないため、純粋なAoS/SoAの同一Payload比較ではない。Hardware Counter、帯域、SIMD、異なるRuntimeやGPUでの効果は未計測。処理頻度と必要Fieldを特定し、製品のデータ構造で確認する。
