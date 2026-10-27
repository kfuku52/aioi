# RAM制御・均等なサイト分割の最終検証（2026-10-27〜28）

公開main `0a9274d8`へRAM予算機能、既存4 local commits、検証したworkspace再利用とCI修正を統合した。
最終ordinary CMake installed binaryは`2b229e9f588ae60cebd66c769ed1817f8e8ad35fb2df31d6ca18f6a6ba5b6d8b`、version`0.1.26-dev`。

## 最終修正

- 同じblock形状でbackend、配列、モデル/枝長依存の遷移行列・固有基底を再利用し、pattern依存の全cache世代を更新する。
- 256 patternsを192+64に分けると毎回再構築になる。RAMに収まる同じ2blockの128+128へ均等化し、再利用を可能にした。
  block数は増やさず、割り切れない場合は元の幅を維持する。素数pattern数でも極小blockへ縮小しない。
- 巨大なC++ cache上限で丸め値が空き容量を超える不具合を修正し、旧libraryの反例と新libraryの成功を保存した。
- Linux参照試験がmacOS専用otoolを呼ぶ既存CI不具合も修正。Python由来のloader上書きをnative子processから外し、
  実行時と同じ環境で既存ELF collectorが全library/pluginのhashを検証する。ワークフローや数値検証範囲は削減しない。

## 完全DTL/DTLX推論

AA8配列×256sites、LG+G4+I、ML、48MiB、all roots、SPR5/K24、100rounds/500000評価、CPU1、seed0。
初回と同じ登録入力で、各1warmup＋3対応計時反復を**全て新規実行**。16/16success、全8組で樹・科学JSON・trace・推定値・探索/停止判断がexact。
既存baseline binary/sourceを固定し、同じhost・collector・条件で交互順を反転して比較した。

| 手法 / 設定 | wall中央値秒 | peak中央値MiB | blocks | success/計時枠 |
|---|---:|---:|---|---:|
| DTL / before | 44.418 | 20.16 | [128, 192] | 3/3 |
| DTL / after | 38.124 | 19.20 | [128] | 3/3 |
| DTLX / before | 88.056 | 21.14 | [128, 192] | 3/3 |
| DTLX / after | 75.650 | 20.14 | [128] | 3/3 |

対応wall比の幾何平均（新/旧）はDTL **0.8581**、DTLX **0.8573**。
この合成AA条件の結果であり、全入力での高速化や生物学的精度の改善を意味しない。
RSS見積もりの小さい差で初回候補が128/192を選んだ影響を保持したうえで、均等化後を別epochで測定した。

## 最終buildと独立監査

Release native79/79、development reference20/20、
Debug-O1 ASan/UBSan79/79が通過。macOS LSanは無効。
Installed empty-PATH version/history/trace/memory契約、allocation fault/recovery、1152 edge/derivative比較、
1000-tip native共有経路、モデル変更、weighted/ambiguous sites、single-tip root、計画overflowとprime/tail形状を検証。
独立監査で最終AA inventory/schema16、memory16、exact pair8、source163、原本bundle22ファイルを確認。
固定work probeは全root/edge/微分bitが一致し、native行列再計算16128→126、BEAGLE行列504→126。
最終probeの初回はSDK未指定の補助compileが標準headerを見つけられず失敗した。全logを保持し、
CMakeで記録した同じSDKを明示して新しいprobe-sdk epochで再実行した。本体のbuild/test失敗ではない。
必要なpartial計算数と枝経路workは同じである。固定workの削減倍率を推論全体へ外挿しない。

## 最終実行物の常設5手法

既存112入力/20family・各1反復、全5手法を最終installed executableで新規実行し、560/560success・reuse/import0。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは全て0。独立key/inventory/resources/RF/JC/schema/final-DTL監査を通過。
60秒wall ceiling、aioi500000評価。共通wall ceilingは同じ消費時間・CPU・尤度評価数を意味しない。

| 手法 | success/予定 | family平均wall秒 | peak MiB | RF |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.1710 | 11.26 | 0.129993 |
| GeneRax_DTL | 112/112 | 0.1771 | 11.31 | 0.098071 |
| aioi_DL | 112/112 | 0.2854 | 6.73 | 0.133551 |
| aioi_DTL | 112/112 | 0.2933 | 6.75 | 0.104577 |
| aioi_DTLX | 112/112 | 0.8987 | 8.32 | 0.086614 |

## 初回の広い検証と限界

[初回候補の256実行](memory_budget_audit_20261027.md)は244success/12partial、128/128科学比較exact。
DNAの7入力/DTL・DTLX・通常/2GiB、AAのML、64配列×1024AAの固定評価prefix、2000配列×5000AAの配列evaluateを含む。
初回source・全raw・監査を保持し、これらの時刻や実行物を最終候補の再測定へ付け替えていない。
均等化の影響があるAA条件と、最終build/配布/全5手法を新規検証した。

RAM指定は安全余白を伴う計画・RSS監視であり、OS hard RSS強制ではない。undated sequence-only/DL/DLX/DTL/DTLX、CPU1が初期対応。
dated/traceback/event inference/local MSCとの併用はexit3。分割時の再計算、入力maskと全site枝profileの保持は残る。
2000配列×5000AAの実測は完全DTL/DTLX ML完走を示さない。GeneRaxに対する一般的速度優位や最大規模保証は主張しない。
Apple M2 Max/macOS、shared lockで直列実行。別の長時間CPU1解析を維持したので、静穏専用hostの結果ではない。
Linux/x86/LSanはローカルでは未検証。GitHub Actionsで別途確認する。

[使い方](memory_budget.md) · [再現手順](../benchmarks/memory_budget_audit_20261027/README.md) · [集計・全状態・hash](validation/memory-budget-uniform-tail-20261027/summary.json)。
最終rawとbuild/installは`benchmarks/results/memory-budget-audit-20261027/uniform-tail/`に保存する。
