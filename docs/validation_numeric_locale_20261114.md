# 入力検証JSONの数値書式を固定

ライブラリで入力検証と時間メタデータをJSONに変換する際、標準の数値書式を使う。
基準版は呼び出し元のC++ロケールに従って冠年齢 `0.25` を `0,25`、
サイト数 `1234` を `1.234` と書き出すことがあった。

独立の120レポートを、2–9種、複数の時間尺度、異なる検出率と1,000以上の
サイト数で検証した。小数カンマと桁区切りを設定した環境で基準版が生成した
120レポートはすべてJSONパースに失敗した。修正版は全件をパースでき、
通常環境の基準版とバイト単位で一致した。独立したパーサーで冠年齢、
根幹長、検出率、種数、サイト数を入力値と照合した。

時間付きの `validate` コマンドも旧版と同一の出力を返した。120レポートを
まとめて出力したプローブを5回ずつ計測した。通常ロケールの中央値は
修正前と修正後の順に wall 12.49 → 11.13 ms、CPU 10.30 → 8.61 ms、
ピークRSS 2.98 → 2.91 MiB。採用の根拠は出力の正しさ。

通常の探索対照2件で尤度・樹・代表調停・イベントが一致した。
Releaseのnative/referenceテストは102件、ASan/UBSanの対象テストは2件すべて成功した。
常設5手法は20独立家族、計560件がすべて成功し、aioiの336件で尤度・樹・
調停・探索軌跡と入力ハッシュが基準版と一致した。

[事前設計](validation/validation-numeric-locale-20261114/design.json) ·
[独立照合と測定値](validation/validation-numeric-locale-20261114/oracle-results.json.gz) ·
[修正前の出力](validation/validation-numeric-locale-20261114/invalid-json-before.txt) ·
[CLI結果](validation/validation-numeric-locale-20261114/dated-validation-cli.json) ·
[通常探索の対照](validation/validation-numeric-locale-20261114/ordinary-search-summary.json) ·
[常設5手法](five_method_comparison.md)

再現時は基準コミット `ac7718d` と修正版それぞれの `aioi_core` に
`probe.cpp` をリンクし、`oracle.py` に出力先、基準版probe、修正版probeを渡す。
