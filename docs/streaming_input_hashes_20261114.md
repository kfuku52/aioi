# 入力ファイルの SHA-256 計算を省メモリ化

入力の来歴を記録・検証するとき、ファイルを64 KiBずつ読み込んでハッシュを計算する。
メモリ上にある文字列も元の領域から直接処理し、末尾のパディングは最大128バイトとした。
ハッシュ値はBOMを含む元バイト列のまま。配列の読み込みや尤度計算は別の処理。

Apple Siliconで同じコンパイラとオプションを使い、同じ入力を両版で交互に計測した。
18サイズに対する全144回でシステムの `shasum -a 256` と一致した。
下表はウォームアップ後の3回の中央値。プロセスはハッシュの計算だけを実行した。

| 入力 | CPU 秒 ↓ | wall 秒 ↓ | ピークRSS MiB ↓ |
|---|---:|---:|---:|
| 16 MiB | 0.0972 → 0.0717 | 0.1074 → 0.0790 | 49.9 → 1.69 |
| 128 MiB | 0.7690 → 0.5597 | 0.8156 → 0.6116 | 386.0 → 1.69 |

128 MiBの対応CPU比は0.730、ピークRSS比は0.00437だった。
この比率はハッシュ処理の測定値。通常探索全体の速度改善はこの測定から推定しない。
ファイルの欠損は両版でエラーになった。macOSではディレクトリの入力を
両版とも空ストリームとして扱う既存挙動を分離して記録した。

[事前設計](validation/streaming-sha256-20261114/design.json) ·
[集計](validation/streaming-sha256-20261114/summary.json) ·
[全計測値](validation/streaming-sha256-20261114/paired-observations.json.gz)

独立参照を含むReleaseテスト102件と、macOS ASan/UBSanの対象3件が通過した。
新しい実行物で常設5手法560件を再実行し、全件成功した。
樹・RFは全560件、aioiの尤度・調停状態・探索軌跡・入力ハッシュは
336件すべてで前の実行物と一致した。
[常設比較](five_method_comparison.md) ·
[実行監査](validation/streaming-sha256-20261114/standing-audit.json)

## 再実行

リポジトリ直下から実行する。計測用ディレクトリに約145 MiBの入力を作る。

```sh
evidence=docs/validation/streaming-sha256-20261114
work=$(mktemp -d)
git show 850f1e2316225e143b2570b87d9cd582bc607241:src/io/sha256.cpp > "$work/before.cpp"
c++ -std=c++20 -O3 -I include "$evidence/probe.cpp" "$work/before.cpp" -o "$work/before-source"
c++ -std=c++20 -O3 -I include "$evidence/probe.cpp" src/io/sha256.cpp -o "$work/after"
python3 "$evidence/measure.py" "$work"
```
