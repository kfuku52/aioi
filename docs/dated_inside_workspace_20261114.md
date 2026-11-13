# 時間付きDTLの補間バッファを再利用

時間付きDTLのinside計算で、常微分方程式の右辺を評価するたびに作っていた補間配列を
inside計算の間で再利用する。各評価はその時刻に有効な枝の値を上書きしてから読む。
Releaseのサンプリングでは、修正前に右辺の計算から繰り返し呼ばれるメモリ確保と解放を確認した。

独立の時間付きDTL・DTLXパネルを、12、24、48種ごとに4条件で比較した。
各サイズをウォームアップ後に5回ずつ、同じarm64 macOSホスト上で単一プロセスを交互に
実行した。時間は各サイズ4条件の合計の中央値。

| 種数 | CPU（ms）↓ | wall（ms）↓ | ピークRSS（MiB）↓ |
|---:|---:|---:|---:|
| 12 | 26.05 → 15.45 | 27.40 → 16.86 | 4.92 → 4.95 |
| 24 | 69.00 → 42.77 | 70.65 → 44.39 | 14.31 → 14.33 |
| 48 | 223.02 → 158.14 | 226.33 → 160.88 | 54.03 → 54.00 |

全12条件で、尤度、観測確率、2種類の絶滅確率、時間グリッド、調停演算数が
一致した。計測対象は種樹と遺伝子樹を固定した時間付き調停の計算。
CLIでは時間刻みの上限を0.0025に揃え、12種のDTLと24種のDTLXで尤度・樹・
数値診断が一致した。24種のDTLXは0.01では基準版の最終尤度検証が通らなかった。
非時間モデルの通常探索2件でも、尤度、樹、履歴、イベント出力が一致した。
Release・参照テスト102件と対象ASan・UBSanテスト2件が通過した。
常設5手法は560件すべて成功し、aioi 336件で科学出力と入力ハッシュが一致した。

[事前設計](validation/dated-rk4-workspace-20261114/design.json) ·
[開発時のプロファイル](validation/dated-rk4-workspace-20261114/development-profile-excerpt.txt) ·
[実測値と入力](validation/dated-rk4-workspace-20261114/measurements.json.gz) ·
[時間付きCLIの対照](validation/dated-rk4-workspace-20261114/dated-cli-results.json.gz) ·
[通常探索の対照](validation/dated-rk4-workspace-20261114/ordinary-search-summary.json) ·
[常設5手法](five_method_comparison.md)

再現時は基準コミット `e460452` と修正版の `aioi_core` に `probe.cpp` をそれぞれ
リンクし、`measure.py` に出力先、基準版probe、修正版probeを順に渡す。
`dated-cli.py` は同じ出力先に生成した入力と両版のCLIを使う。
