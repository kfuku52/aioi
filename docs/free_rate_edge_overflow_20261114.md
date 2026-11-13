# FreeRateの枝尤度で中間積のオーバーフローを回避

枝尤度のスペクトル展開は、生成行列の固有値、枝長、カテゴリ速度を掛けて
指数関数を計算する。固有値と枝長の積が先にオーバーフローすると、十分に遅い
カテゴリで実効距離が有限でも、そのカテゴリの遷移が飽和した値になることがあった。
この条件では枝長とカテゴリ速度を先に掛ける。枝尤度と枝長微分で同じ補正を使う。

開発時の2葉JC+R2例では、枝長が `1.4e308` のとき、枝尤度が全樹尤度より
0.220 nat低かった。別の3葉DNAと4葉アミノ酸の入力で、JC、HKY、GTR、LG、WAGと
3種類のFreeRate混合を比較した。+Iと速度ゼロのカテゴリを含む。
独立のSciPy行列指数とpruningを参照に、各混合で2枝、3枝長の計90条件を照合した。

| 比較 | 旧版の最大絶対差 ↓ | 新版の最大絶対差 ↓ | 件数 |
|---|---:|---:|---:|
| 枝尤度（nat） | .453 | 1.42×10⁻¹³ | 90 |
| 微分関数が返す尤度（nat） | .453 | 1.42×10⁻¹³ | 90 |
| 相対枝長に対する勾配 | .369 | 7.10×10⁻¹⁰ | 60 |

旧版は枝尤度の78/90件で許容差 `2e-8` natを超え、新版は全件が基準内だった。
全樹尤度は両版とも全件で同じ許容差内。勾配は相対枝長での中心差分と照合した。
この修正で評価したのは浮動小数点の上限付近での数値精度。
通常探索の4ペアでは尤度、樹、調停、探索軌跡が一致した。
独立参照付きRelease 102件とASan/UBSanの対象3件が通過した。
常設5手法560件が成功し、aioi 336件の科学出力と入力ハッシュが一致した。

[事前設計](validation/edge-asrv-overflow-20261114/design.json) ·
[独立照合の全結果](validation/edge-asrv-overflow-20261114/independent.json.gz) ·
[誤差と実行物の監査](validation/edge-asrv-overflow-20261114/oracle-summary.json) ·
[実時間・CPU・RSS](validation/edge-asrv-overflow-20261114/probe-resource-observations.json) ·
[照合コード](validation/edge-asrv-overflow-20261114/oracle.py) ·
[常設5手法](five_method_comparison.md)

再現時は基準コミット `b53d10e` と新版を同じRelease設定でビルドする。
`holdout.cpp` をそれぞれの `aioi_core` と対応するBEAGLEにリンクし、
両方の実行物を `oracle.py` に渡す。照合にはNumPyとSciPyを使う。
