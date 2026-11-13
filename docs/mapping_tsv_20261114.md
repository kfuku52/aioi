# 遺伝子–種マッピングの読み込みを省メモリ化

`gene<TAB>species` のマッピングを行と列のビューで読み取り、最終的な
遺伝子–種マップを直接作る。各行に `gene` と `species` をキーとする
中間マップを作る処理を省いた。入力が不正な場合は従来のパーサーで
診断し、後続行の列数エラーを先行行のIDエラーより優先する挙動を保つ。

Apple SiliconのReleaseビルドで、ファイル読み込み、パース、全マップの
チェックサム計算を同一プロセスで測った。各入力で実行順を交互にし、
ウォームアップの1ペアを除いた7ペアの新版／旧版比の中央値を示す。

| マッピング行数 | CPU秒 新／旧 ↓ | wall秒 新／旧 ↓ | ピークRSS 新／旧 ↓ |
|---|---:|---:|---:|
| 512 | 1.003 | 1.073 | .915 |
| 30,000 | .614 | .632 | .450 |
| 120,000（独立入力） | .634 | .632 | .406 |

120,000行ではCPU時間の中央値が0.111秒から0.068秒、ピークRSSが
70.3 MiBから28.5 MiBに低下した。512行のwall中央値は旧版0.00319秒、
新版0.00333秒で、プロセス起動を含む。表はマッピング読み込みの計測値。

別の400入力では27件のマップと373件のエラーコード・メッセージが全件一致した。
UTF-8、CRLF、空行、空白を含むID、末尾改行なし、重複IDと後続の列数エラーを含む。
実データCYP81Qと合成DNAの通常探索でも、尤度、樹、調停と探索軌跡が一致した。
独立参照付きRelease 102件と対象のASan/UBSan 2件を通過した。

[事前設計](validation/mapping-tsv-20261114/design.json) ·
[対応計測](validation/mapping-tsv-20261114/paired-results.json) ·
[環境・入力ハッシュ](validation/mapping-tsv-20261114/environment-and-checks.json) ·
[通常探索の照合](validation/mapping-tsv-20261114/cli-summary.json) ·
[常設5手法](five_method_comparison.md)

再実行時は基準コミット `3e86853` と新版を同じRelease設定でビルドする。
`docs/validation/mapping-tsv-20261114/probe.cpp` をそれぞれの `aioi_core`
および対応するBEAGLEライブラリとリンクし、作業ディレクトリに
`base/probe` と `probe` として置く。同じディレクトリを第一引数に
`measure.py` を `baseline`、`paired` の順に実行する。
