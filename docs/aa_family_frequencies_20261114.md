# 家族ごとのアミノ酸組成を用いる試験

WAGの交換可能性を固定し、平衡頻度だけを各家族の学習用配列から推定した。
頻度の推定には学習列の残基カウントと、WAG頻度に配分した20残基分の
疑似カウントを使った。家族間で情報を共有していない。IQ-TREEも
配列からアミノ酸頻度を推定する `+F` を提供している。
[IQ-TREEの置換モデル](https://iqtree.github.io/doc/Substitution-Models#amino-acid-frequencies)

固定した24家族の生成樹で、WAGの平衡頻度を使う条件と、頻度を家族ごとに
変えた条件の配列をそれぞれ生成した。先頭80%のサイトで頻度を推定し、
残り20%の予測尤度を独立の行列指数とpruningで計算した。
両比較で生成樹・枝長・ガンマ速度カテゴリは共通。

| 生成条件 | 家族数 | 留保サイト当たりの平均差（nat）↑ | 家族対応95%区間 |
|---|---:|---:|---:|
| 家族ごとに異なる組成 | 24 | +0.2372 | +0.1785 ～ +0.3027 |
| WAGの組成 | 24 | −0.0528 | −0.0702 ～ −0.0360 |

48条件すべてで両モデルの尤度を計算できた。WAGの組成が正しい場合の
平均低下が、事前に定めた0.03 nat/siteの許容幅を超えたため、実装は見送った。
固定した生成樹での配列予測を測った段階で、通常探索の樹・根・イベント精度は未測定。

[事前設計](validation/aa-family-frequencies-20261114/design.json) ·
[全家族の結果](validation/aa-family-frequencies-20261114/results.json) ·
[再実行コード](validation/aa-family-frequencies-20261114/screen.py)

再実行にはFreeRate試験で保存した `simulation/manifest.json` が必要。
そのSHA-256は `ba8ea11fd3d5b546f3a1e119f1e5f6a8b7d23f4674fcc7aa10112f46a37f48c6`。
SciPyとNumPyがある環境で、コードにリポジトリ・FreeRateアーカイブ・出力先を順に渡す。
