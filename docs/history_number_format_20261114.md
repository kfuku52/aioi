# 調停履歴のJSONを数値ロケールに依存させない

調停履歴のJSON出力に既存のJSON数値フォーマッタを使う。旧版では、呼び出し元が
小数点をカンマにするC++ロケールを設定すると、枝長 `0.25` が `0,25` と
出力され、JSONを読み込めなかった。

DL、DLX、DTL、DTLXの独立96入力で代表履歴を復元し、同じ履歴を通常ロケールと
小数カンマ・桁区切り付きロケールで出力した。後者でPythonのJSONパーサーが拒否した
文書は96件から0件になった。通常ロケールでの全96文書は旧版とバイト単位で一致し、
修正版はロケールを変えても同じ文書を返した。パネルには重複129件、転移46件、
X1ブロック45件を含む。非有限値の入力は、両版が同じエラーで拒否した。

通常ロケールで96履歴を復元・出力した5回の中央値は、旧版から修正版で
wall 16.76 → 16.41 ms、CPU 15.05 → 14.79 ms、ピークRSS 4.20 → 4.34 MiB。
この短い計測では速度やメモリの改善を判定していない。
通常探索の対照2件は、尤度・推定樹・イベント出力が一致した。
Release・参照テスト102件と対象ASan・UBSanテスト3件が通過した。
常設5手法は560件すべて成功し、aioi 336件で科学出力と入力ハッシュが一致した。

[事前設計](validation/history-number-format-20261114/design.json) ·
[独立照合と計測](validation/history-number-format-20261114/oracle-results.json.gz) ·
[通常探索の対照](validation/history-number-format-20261114/ordinary-search-summary.json) ·
[常設5手法](five_method_comparison.md)

再現時は `probe.cpp` を基準コミット `579ceb6` と修正版それぞれの `aioi_core` に
リンクし、`oracle.py` に出力先、基準版probe、修正版probeを順に渡す。
