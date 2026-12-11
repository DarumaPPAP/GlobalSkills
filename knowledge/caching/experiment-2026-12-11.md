# 初回キャッシュ・処理再利用実験（2026-12-11）

状態：提供された実測ログと配布ソースの照合・再集計済み。独立査読、別環境での再実行は未実施。研究用の人工Workloadであり、本番採用の証明ではない。

## 原典と識別

- ユーザー提供の `results.zip`、SHA-256 `57eb38804c4d7c4c69bccc9617cf993226fae3ac2df0733d5f3b76e70c337976`。
- 配布ソース `SoftwareResearch-net11.zip`、SHA-256 `7e952c5f911f1b6bd62d6411f1660c5c4063b827328cfc7754cf8cec16fe145b`。docs/experiments.md、src/Workloads.cs、CacheCases.cs、ConcurrentCases.cs、ResourceCases.cs、Program.csを参照。ログのsourceはunversionedであり、配布ZIPと実行Assemblyの完全一致は証明されていない。
- 元データ：results/runs.jsonl、benchmarks.jsonl、validation.jsonl、execution.log、report.html。原本は元の会話添付に存在し、恒久的なDevelopmentEvidence取得URLはまだ登録されていない。ここでは代表的な観測値のみを知識の根拠として記述し、元ログを複製しない。マシン名は記載しない。
- Windows x64、.NET 11.0.1、論理CPU 16、Workstation GC、Seed 1729、Stopwatch周波数10 MHz。SDK 11.0.101とxUnit 8/8成功はユーザーのコンソール出力による。

## 実行履歴

| Run ID | 内容 | 完了 |
|---|---|---:|
| 2d57c53134e24fdf871e3ececd90e2a4 | Quick、正当性のみ | 94/94 |
| a63f101766384a59aed6beb95de964e2 | Extended、正当性のみ | 241/241 |
| 332c55d9592e41ed984f7fe6f2b8bd48 | Quick、BDN、UC-01 | 8/8 |
| e7f3f80fd693425d940d863947ed4887 | Extended、Stopwatch | 241/241 |

validation.jsonlの584行は全てpassed、equal=true、invariants=true。14 UC、71条件、241比較に対して各30計測サンプル（計7,230、Warmup3回）。BDNの8件は別計測。初回QuickのAssembly SHA-256は1FFF9ABAC65C7100650A04C47F7CCBBC4EB0E3631C9A43EC42EBEDFEC2917D48、後続3回はC0F5A081C36CE80B9553A7E92E4BFB3D047C8CF5130135AFCCEAB76F4774207D。変更理由は未確認。

## 読み方と限界

各知識ノートの数値はExtended Runのbenchmarks.jsonlでcaseId・condition・methodを指定し、medianNsを1,000で割ったµs。速度比は同じ条件・EngineのBaseline中央値/比較中央値。Metricsは事前正当性検証時の値、各計測のMetricsはsampleMetricsに別記。Allocationはプロセス全体の平均割当バイト数で、常駐メモリやピークとは異なる。P95は30回のトレース全体時間の経験分位であって個別要求のTail Latencyではない。

出力の一致と実装済みInvariantを検証したことは、全状態・全入力での正当性を証明しない。Stopwatchでは初期化、入力作成、結果配列、実験内のI/Oを含む有限トレースを計測。結果ログI/Oは区間外。241件中25件でP95が中央値の2倍超。単一環境・Seed、方式を順次測定、Warmup3回のためJIT、GC、OS、計測順の影響を切り分けていない。

UC-01/smallではStopwatchのLinearSearch 36.75 µs、Dictionary 23.65 µs、BDNでは約6.93 µs、2.50 µs。順位は一致するが絶対値が異なる。BDNはUC-01のみ、他UCの数値と混ぜない。UC-10の性能判断は論理待機tickで行い、実I/O時間ではない。

## 次に検証する候補（未実施）

- UC-02/05：再計算コストと再利用率を独立に変え、損益分岐点を調べる。
- UC-03/04：50〜100%変更、読者数、依存構造、出力変化率を変える。
- UC-06〜08：再取得コスト、容量、実アクセスTrace、最適化済みPolicyの比較。
- UC-09/12：高価なCPU処理と実非同期I/Oを区別し、同期、競合、容量偏りを測定。
- UC-10/11/13/14：実I/OとHardware Counter、常駐領域、等価Payload、実アプリケーションのWorkloadを必要に応じて確認。
- 有力な条件をBDN、複数Seed、実Workloadで再確認。今回の実験で決まっていない境界を固定値にしない。

[知識索引へ戻る](README.md)。
