# 極端な枝長での調停重みの正規化

実験設定 `--species-units substitutions --undated-branch-model scaled` は、
種樹の各枝長を非根枝の算術平均で割って、調停で使う重みを求める。
枝長をすべて同じ倍率で変えても比率は変わらない。旧版では平均が非正規化数の範囲で
丸められたり、arm64 macOS で総和がオーバーフローしたりすると、重みが変わるか、
入力が拒否された。該当する場合は最大枝長を基準に換算してから平均を求める。

独立の150樹を3尺度で評価し、入力の倍精度値を厳密な有理数として扱う参照計算と
比較した。旧版との不一致は極小尺度で81/150件、極大尺度で142/150件だった。
修正版は両尺度で0件。通常尺度の全150件は旧版とビット単位で一致した。
1種のみ、全枝長ゼロ、枝長欠損の対照3件も、期待した受理・拒否に一致した。
ネイティブAPIの対照では、負または無限大の枝長を拒否することも確認した。

固定DTLの照合では、同じ枝長比を持つ極小・通常・極大の種樹で、配列・調停・総合
対数尤度と出力遺伝子樹が一致した。極小尺度の旧版は調停対数尤度が約0.0315ずれ、
極大尺度は入力エラーだった。この設定で代表履歴を求めると、CLIは両版で未対応と
報告する。通常の探索対照2件は、両版で完走し科学出力が一致した。

同じホストでの通常探索2件では、修正前に対する修正後の比は平均で
wall 1.002、CPU 1.001、ピークRSS 0.993だった。今回の採用根拠は
枝長の尺度に対する数値精度。
Release・参照テスト102件と対象ASan・UBSanテスト2件が通過した。
既定の一定の枝重みを使う常設5手法の560件はすべて成功し、aioi 336件の樹、
尤度、調停、探索軌跡、入力ハッシュが基準版と一致した。

[事前設計](validation/scaled-exposure-normalization-20261114/design.json) ·
[有理数参照との照合](validation/scaled-exposure-normalization-20261114/oracle-results.json.gz) ·
[固定DTL](validation/scaled-exposure-normalization-20261114/fixed-dtl-results.json) ·
[通常探索](validation/scaled-exposure-normalization-20261114/ordinary-search-summary.json) ·
[常設5手法](five_method_comparison.md)

再現時は基準コミット `7b8dd7c` と新版の `aioi_core` に `probe.cpp` を
それぞれリンクする。`oracle.py` に出力先・旧版・新版の順で probe のパスを渡す。
同じ順序で CLI バイナリを `cli.py` に渡すと固定DTLの照合を再実行できる。
