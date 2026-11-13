# 時間付き調停で重み1の結合を直接使う

時間付きDTLの各内部ノードとDTLXの2葉クレードでは、結合の候補が重み1の
1項だけになる。その場合は結合時に正規化済みの配列を使う。基準版は重み付き和の
処理でもう一度配列をコピーして正規化していた。

独立の12家族を24、48、96種のDTLとDTLXに分けた。同じarm64 macOSホストで、
各セルの2家族をウォームアップ後に旧版・修正版を交互に5回ずつ実行した。
表は中央値。時間刻みの上限は両版で0.0025。全条件で尤度、観測確率、絶滅確率、
時間グリッドと調停の演算数が完全に一致した。

| 種数 | モデル | CPU（秒）↓ | wall（秒）↓ | ピークRSS（MiB）↓ |
|---:|---|---:|---:|---:|
| 24 | DTL | .0448 → .0408 | .0464 → .0424 | 7.34 → 6.84 |
| 24 | DTLX | .1081 → .1088 | .1105 → .1105 | 17.86 → 16.89 |
| 48 | DTL | .1334 → .1211 | .1363 → .1230 | 21.56 → 19.66 |
| 48 | DTLX | .3490 → .3517 | .3531 → .3548 | 43.36 → 38.83 |
| 96 | DTL | .4601 → .3783 | .4625 → .3826 | 59.09 → 54.86 |
| 96 | DTLX | 1.2202 → 1.2287 | 1.2235 → 1.2348 | 122.39 → 122.41 |

時間付きCLIでは24種のDTLと48種のDTLXで尤度・遺伝子樹・数値診断が一致した。
非時間モデルの通常探索2件でも、尤度・樹・履歴・イベント出力が一致した。
Release・参照テスト102件と対象ASan・UBSanテスト2件が通過した。
常設5手法の560件はすべて成功し、aioiの336件で科学出力と入力ハッシュが一致した。

[事前設計](validation/dated-single-term-20261114/design.json) ·
[サンプリング結果](validation/dated-single-term-20261114/development-profile-excerpt.txt) ·
[実測値と入力](validation/dated-single-term-20261114/measurements.json.gz) ·
[時間付きCLI](validation/dated-single-term-20261114/dated-cli-results.json.gz) ·
[通常探索](validation/dated-single-term-20261114/ordinary-search-summary.json) ·
[常設5手法](five_method_comparison.md)

再現時は基準コミット `93bec88` と修正版の `aioi_core` に `probe.cpp` を
リンクし、`measure.py` に出力先、基準版probe、修正版probeを順に渡す。
`dated-cli.py` は生成した入力と両版のCLIを使う。
