# RAM制御の監査・修正・ボトルネック削減（2026-10-27）

公開main `0a9274d8`へRAM予算機能と既存4 local commitsを統合し、通常CMakeで独立にbuildした。
元のdirty worktreeや別件の未公開コードは取り込まない。software versionは`0.1.26-dev`。

これは初回候補`f16ee60d`の記録。末尾blockを均等化した最終版の結果は
[追加修正と最終検証](memory_budget_uniform_tail_20261027.md)を参照。初回sourceはrawの`first-candidate-source/`へ固定した。

## 修正内容

- 同じ大きさ・compact tip配置のサイトブロックで計算backend、確保済み配列、遷移行列、固有基底を再利用する。
  leaf/inside/outside/代表site/BEAGLE partialの全pattern依存世代を失効させ、重みとtipを再登録する。
- pattern数やambiguityによってbackend配置が変わる場合は、前のblockを破棄してから再構築する。同時に2blockを保持しない。
- 極端なcache byte指定で比例配分の浮動小数点丸めが空き容量を超える問題を修正。
  旧libraryのSIZE_MAXでのresource errorを再現し、新版で予算内を確認した。CLIの通常上限より大きいC++ API境界例である。
- 公開済みAA/探索/compact-tip最適化と、既存のcache確保失敗rollbackを保持した。
- upstream CIの参照3件がLinuxでotoolを呼ぶ不具合を修正。既存ELF collectorで全library/pluginのfingerprintを保持し、参照3件とcollector契約を再検証した。

## 検証

- Release native 79/79、development reference 20/20、Debug-O1 ASan/UBSan 79/79が通過。macOS LSanは無効。
- Empty-PATH installed version/history/traceとmemory CLI契約を検証。通常native build/runtimeへのPython依存追加はない。
- 対応256実行のinventory/schema、128組の樹・科学JSON・trace・推定値・探索/停止判断を独立照合。
- 144実行で外側process peakが指定容量内。DNAの独立JC尤度224件、source fingerprintを監査。
- Single-tip rootの反復block更新、weighted/ambiguous sites、NNI、モデル更新、1000-tip native共有経路、割当失敗後の復旧を含む。
- 固定work probeのroot/edge/微分bit transcriptが一致。行列再計算counterはraw probe結果へ保存した。

## 完全推論とbounded prefix

DNAはJC /7既知入力 / DTL・DTLX / ML / all roots / SPR5 / K24 /100rounds /10^9評価 /CPU1。
AAはLG+G4+I /8配列×256sites / ML /48MiB /500000評価。1warmup＋3対応反復。
64配列×1024sitesは128MiB /固定率 /40評価 /1roundのpartial prefixで、完走時間と区別する。

| Panel / method | 新/旧wall幾何平均比 | 最大cell中央値比 |
|---|---:|---:|
| dna-default / DTL | 0.9954 | 1.0252 |
| dna-default / DTLX | 0.9969 | 1.0100 |
| dna-auto / DTL | 0.9904 | 1.0080 |
| dna-auto / DTLX | 1.0006 | 1.0318 |
| aa / DTL | 0.8900 | 0.8427 |
| aa / DTLX | 1.0146 | 1.0053 |
| prefix / DTL | 0.8059 | 0.8082 |
| prefix / DTLX | 0.7811 | 0.7801 |

| AA / method / variant | 状態 /計時枠 | wall中央値秒 | peak中央値MiB | block |
|---|---|---:|---:|---|
| aa / DTL / before | {'success': 3} /3 | 44.914 | 18.72 | [128] |
| aa / DTL / after | {'success': 3} /3 | 38.177 | 19.33 | [128, 192] |
| aa / DTLX / before | {'success': 3} /3 | 88.314 | 21.09 | [128] |
| aa / DTLX / after | {'success': 3} /3 | 88.859 | 22.69 | [192] |
| prefix / DTL / before | {'partial': 3} /3 | 0.288 | 50.17 | [128] |
| prefix / DTL / after | {'partial': 3} /3 | 0.231 | 39.66 | [128] |
| prefix / DTLX / before | {'partial': 3} /3 | 0.296 | 51.31 | [128] |
| prefix / DTLX / after | {'partial': 3} /3 | 0.231 | 38.84 | [128] |
| large / none / before | {'success': 2} /2 | 12.259 | 1417.27 | [320] |
| large / none / after | {'success': 2} /2 | 10.701 | 1416.05 | [320] |

largeは2000配列×5000アミノ酸、2GiB、reconciliation noneの配列尤度evaluateで、各2反復。
**完全DTL/DTLX ML推論の測定ではない。** 型・入力・モデル・探索設定を変えた比較へ外挿しない。

## 常設5手法

既存112入力/20family、各1反復、60秒wall ceiling、aioi500000評価。全5手法を実installed binaryで新規実行。
560/560 success、reuse/import0。partial/timeout/failed/missing/unavailable/late-output/cache-errorは全て0。
同じwall ceilingは同じ消費時間・CPU・尤度評価数を意味しない。

| 手法 | success/予定 | family平均wall秒 | peak MiB | RF |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.1732 | 11.26 | 0.129993 |
| GeneRax_DTL | 112/112 | 0.1807 | 11.31 | 0.098071 |
| aioi_DL | 112/112 | 0.2896 | 6.66 | 0.133551 |
| aioi_DTL | 112/112 | 0.2965 | 6.70 | 0.104577 |
| aioi_DTLX | 112/112 | 0.9110 | 8.26 | 0.086614 |

## 制限と記録

- RAM指定は事前計画・安全余白・RSS監視による予算で、OS hard RSS強制ではない。
- 分割時の尤度再計算は残る。全ての入力で高速化する保証や、GeneRaxに対する一般的優位を主張しない。
- 初期対応はundated sequence-only/DL/DLX/DTL/DTLX、CPU1。dated/traceback/event inference/local MSCとの併用はexit3。
- Apple M2 Max /macOS、shared lockで直列化。別の長時間CPU1解析を維持したので、専用静穏hostの結果とはしない。
- Linux/x86とLSanはこのローカル試験では実証していない。通常CIで別途確認する。

[使い方](memory_budget.md) · [再現手順](../benchmarks/memory_budget_audit_20261027/README.md) · [全状態・監査](validation/memory-budget-audit-20261027/summary.json)。
raw、失敗を含むcommand log、frozen source、通常/ASan build、installは`benchmarks/results/memory-budget-audit-20261027/`へ保存。
