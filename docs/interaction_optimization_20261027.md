# AA basis reuse and zero-transfer setup (0.1.24-dev)

LG/WAG の固定 Q 行列の固有値分解を、Gamma/I の再適合ごとに作り直していた。
2 個の不変な分解だけを遅延初期化して再利用する。返却する各モデルの配列所有権は独立し、
Gamma/I の率・重みは毎回計算する。初回の並行呼び出しと返却値の書換えを検証した。
両基底が作られた後の追加保持量は 840 doubles（6720 bytes）と 4 vector の管理領域。
初回計算は必要であり、RSS 削減は主張しない。

転送率が厳密にゼロの triangular backend では、証明・絶滅確率・隠れ事象の準備中の
recipient means はすべてゼロ係数で消える。この集計を省く。
ゼロ境界の転送率微分には完全な recipient 演算を保持し、独立 positive-subtree
reference との尤度一致・片側有限差分を追加検証した。

比較親は `61fd1e165fc91b26757927f1a9b8745033fd64a6`（公開 0.1.23-dev）。
他スレッドで公開済みの workspace/SIMD/transition/gradient/event-history 実装を含む。
親の変更対象 2 translation units から control を作り、ヘッダ、Release flags、
0.1.24-dev metadata、BEAGLE ライブラリを候補と一致させた。
link map で候補側の同一 units が control に入らないことを確認した。
[ソース差分](validation/interaction-publication-20261027/source.patch.gz)、
[再実行手順](../benchmarks/interaction_fixes_20261027/README.md)。

## 検証

Release native **75/75**、参照有効構成 **95/95**（native 75 + development 20）、
SIMD OFF **75/75**、macOS O1 ASan/UBSan **75/75** が通過した。
既存 delivery entrypoint の install/version contract も Release と scalar で通過。
installed binary では PATH を空にし、Python/library-path overrides を除去した環境で
version/resources、DNA/AA evaluate/infer の **6/6 commands 成功**。
macOS では `detect_leaks=0`。今回 Linux/LSan や別アーキテクチャは実行していない。
開発 Python oracle は参照試験とベンチマーク専用で、製品の起動経路に追加しない。

## 固定パネルの性能

Apple M2 Max / macOS 27.0.1 arm64、1 worker、共有 lock 下で build/test/timing を直列化。
12 cells それぞれ warmup 1 組 + AB/BA 7 組、**192/192 timed processes 成功**。
10 cells の追加 20 processes で、各実装 737196 個の double の全ビットを比較し一致した。
失敗・partial・timeout・missing・未実行 0。外れ値は除外していない。
以下は候補/control の対応比の中央値。時間の絶対値は各実装の中央値（秒）。

| preparation | control 内部秒 | 候補 内部秒 | 内部 wall 比 | process wall 比 | process CPU 比 | peak RSS 比 |
|---|---:|---:|---:|---:|---:|---:|
| JC | 0.002067 | 0.002084 | 1.0149 | 1.0659 | — | 0.9840 |
| HKY+G4+I | 0.114431 | 0.114264 | 0.9985 | 0.9981 | 1.0000 | 0.9847 |
| GTR+G4+I | 0.111704 | 0.112817 | 1.0016 | 0.9977 | 1.0000 | 0.9769 |
| LG | 1.006741 | 0.005069 | 0.0050 | 0.0110 | — | 0.9766 |
| WAG | 0.990617 | 0.005058 | 0.0051 | 0.0112 | — | 0.9843 |
| LG+G4+I | 1.096145 | 0.109731 | 0.0996 | 0.1049 | 0.0926 | 0.9701 |
| WAG+G8+I | 1.234760 | 0.254530 | 0.2061 | 0.2099 | 0.2033 | 0.9632 |
| LG-cold | 0.000209 | 0.000209 | 0.9900 | 0.9647 | — | 0.9917 |
| WAG-cold | 0.000195 | 0.000193 | 0.9896 | 0.9877 | — | 0.9917 |
| zero-4 | 0.000512 | 0.000488 | 0.9391 | 0.9908 | — | 1.0131 |
| zero-64 | 0.004702 | 0.003962 | 0.8372 | 0.9410 | — | 0.9946 |
| zero-1000 | 0.062412 | 0.046431 | 0.7494 | 0.7884 | 0.6667 | 1.0066 |

model は 5000 回の準備、cold は新規 process の初回 1 回、zero は 50 context の構築と
4-gene tree の評価。zero の種数は 4/64/1000。1000-species の結果は 10000-gene
推論の完走を意味しない。短い CPU 時間は collector の丸めでゼロとなり比を出さない。
JC の process wall 比 1.066 は短い起動込み測定の変動としてそのまま残す。
DNA の内部時間はほぼ同じで、cold 初回の改善も主張しない。

## CLI 全体の独立反復

既存の 8 配列/8 種/128 sites、6 条件を固定して 2 series を実行した。
各 cell warmup 1 組 + measured 7 組、両 series それぞれ 96/96 processes 成功。
pilot baseline による既定の短時間条件（<0.25 秒）は今回は該当しなかった。
科学 JSON、tree、search trace、評価回数、その他の出力と inventory が厳密一致した。
除外した項目は arguments、runtime.seconds、runtime.peak_rss_bytes だけ。

| CLI cell | 確認 control wall 秒 | 確認 候補 wall 秒 | pilot wall 比 | 確認 wall 比 | 確認 CPU 比 | 確認 peak 比 |
|---|---:|---:|---:|---:|---:|---:|
| dna-gtr-i-none | 0.2464 | 0.2492 | 0.9996 | 1.0022 | 1.0000 | 1.0071 |
| dna-gtr-i-dl | 0.3227 | 0.3236 | 0.9963 | 0.9984 | 1.0000 | 1.0000 |
| aa-lg-i-none | 0.7993 | 0.7548 | 0.9410 | 0.9387 | 0.9487 | 1.0000 |
| aa-lg-i-dl | 0.9865 | 0.9109 | 0.9214 | 0.9220 | 0.9184 | 1.0059 |
| aa-lg-control-none | 0.6486 | 0.6363 | 0.9773 | 0.9791 | 0.9841 | 1.0018 |
| aa-wag-i-none | 0.8089 | 0.7585 | 0.9316 | 0.9392 | 0.9367 | 1.0000 |

6 cell 比の幾何平均は pilot 0.9607、確認 0.9627。
既存 gate（平均 ≤0.97、各 wall ≤1.05、peak ≤1.1、全出力一致）を両方満たした。
AA Gamma/I の wall 短縮は確認 series で約 6.1–7.8%。DNA の速度改善は主張しない。
これは関連した小規模タイミング入力であり、独立した生物学的精度 cohort や
大規模 family 全般の速度向上を示すものではない。

## 公開前の取り込みと以前の候補

最初の比較親は `0679e371452af5c076409202ac16a80616798a66`、候補は 0.1.23-dev だった。
検証中に別スレッドが figures/schema と 0.1.23-dev を main に公開したため、最新親へ取り込み、
0.1.24-dev でソース・schema・最終バイナリの全検証を再実行した。
旧候補は 560 の比較実行を終えた後、ソース凍結チェックで後続監査を停止した。
公開版の成功結果には混ぜない。

旧候補の初回参照構成では scipy/jsonschema の開発 import path 不足で 9/95 が失敗した。
明示 PYTHONPATH で失敗 9 件だけを再実行し 9/9 通過した記録を保持した。
0.1.24-dev の参照構成は最初から適切な開発環境で 95/95 通過。
[旧候補の receipt](validation/interaction-publication-20261027/superseded-v23/receipt.json)、
[元の失敗](validation/interaction-publication-20261027/superseded-v23/release-reference-tests.log)、
[再実行](validation/interaction-publication-20261027/superseded-v23/release-reference-retry.log)、
[取り込み記録](validation/interaction-publication-20261027/superseded-v23/retargeted.json)。

## 常設 5 手法の再測定

| 手法 | success / partial / failed / timeout / missing / other（予定） | 共通組 RF↓ | wall 秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/0/0/0/0/0（112） | 0.129993 | 0.1777 | 11.2729 |
| GeneRax_DTL | 112/0/0/0/0/0（112） | 0.098071 | 0.1846 | 11.3158 |
| aioi_DL | 112/0/0/0/0/0（112） | 0.133551 | 0.2944 | 6.7345 |
| aioi_DTL | 112/0/0/0/0/0（112） | 0.104577 | 0.3007 | 6.7313 |
| aioi_DTLX | 112/0/0/0/0/0（112） | 0.086614 | 0.9234 | 8.3395 |

常設 112 入力/20 family の 560/560 が成功、共通組 112/112、全て新規実行。
partial/failed/timeout/missing/other 各 0、再利用/import 0。2026-10-27 JST、
各 1 反復・worker 1・command 全体 60 秒・aioi 総評価上限 500000。
同じ wall 上限は消費時間・評価数を揃えた比較を意味しない。
GeneRax DL/DTL、aioi DL/DTL/DTLX を結果によらず全て固定した。
[全 status・条件・限界](five_method_comparison.md)、[独立監査](validation/interaction-publication-20261027/five-audit.json)。

最終 binary SHA-256: `5ffb0b81a9efe78d2ee5f2718385af0806626ee990695865af8e046f594bba8a`。
560 の key/inventory/row と resource receipt、1120 RF、224 GeneRax output contract、
336 native schema/default ML/independent JC/final DTL を監査し通過した。
独立 JC 最大差 1.18e-11。原仕様 bundle 21 ファイルを manifest と親の内容に照合し一致した。
[最終 receipt](validation/interaction-publication-20261027/publication-receipt.json)、
[Release](validation/interaction-publication-20261027/release-receipt.json)、
[scalar](validation/interaction-publication-20261027/scalar-receipt.json)、
[ASan/UBSan](validation/interaction-publication-20261027/safety-tests.log)、
[空 PATH](validation/interaction-publication-20261027/installed-empty-path-receipt.json)。
