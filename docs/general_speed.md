# 配列尤度と枝長探索の高速化

定速DNAの枝尤度では、カテゴリが1つなら有限なサイトの正規化係数が1になる。
通常の枝長試行では4状態の内積を直接評価する。極短枝・確率が小さいサイト・
欠測により確率がゼロになる場合は既存の正の遷移確率を使う経路で評価する。
入力を変えずに使える遷移行列の再利用は、FreeRateに加えてLGとWAGにも適用した。
ネイティブの枝尤度では、全要素を上書きする配列の事前ゼロ埋めを省いた。

事前プロファイルでは、小規模DNAのDL/DTLで枝長探索が実行時間の約6〜9割。
アミノ酸の代表例では枝長探索が約6〜8割で、全樹の配列尤度と枝長プロファイルの
計算が大半を占めた。各時間には入れ子の計測が含まれる。
カテゴリごとに枝長と固有値の積をまとめる別案は、一部のアミノ酸家族で丸め差が
探索軌跡に波及したため、採用を見送った。
[プロファイル](validation/general-speed-20261113/baseline-profile.json) ·
[見送った案](validation/general-speed-20261113/rejected-category-hoist-summary.json)

直前のFreeRate高速化を含む実行物を基準にした。通常探索では、同じ入力・初期樹・
評価回数上限で両版を交互に実行した。1,000葉の比較では同じ配列・枝長で、
根の尤度と3枝の尤度プロファイルを評価し、出力のビット列を照合した。
1 CPUのMacで実行。CPU、wall、ピークRSSはプロセス単位で計測した。
測定時には他の検証も並行しているため、wallの差はCPUと併せて解釈する。
[比較設計](../benchmarks/general_speed/design.json) ·
[通常探索の入力コマンド](validation/general-speed-20261113/profile-cases.json)

## 1,000葉での同一作業

各モデル1ペアのウォームアップと5ペアの計測を行い、計24ペアの全出力ハッシュが一致した。
表はウォームアップを除いた比の中央値。高速化はLGで確認し、他モデルのCPU差は小さかった。

| モデル・サイト数 | CPU 新版 / 旧版 ↓ | wall 新版 / 旧版 ↓ | ピークRSS 新版 / 旧版 ↓ |
|---|---:|---:|---:|
| JC・512 | 1.007 | 1.038 | .997 |
| GTR+G4+I・1,536 | 1.006 | .956 | .999 |
| LG+G4+I・768 | .936 | .942 | 1.000 |
| WAG+G8+I・1,056 | .984 | .961 | .999 |

[実測値](validation/general-speed-20261113/large-rows.jsonl.gz) ·
[集計](validation/general-speed-20261113/large-summary.json)

## 通常探索

常設のDNA JC比較は、20家族の112入力を各手法で実行した。
aioi 336件とGeneRax 224件がすべて成功した。GeneRaxの出力は
実行キーと全出力を照合して再利用した。全560件の樹・RFと、aioiの尤度、
推定モデル・評価回数・調停状態・探索軌跡が前版と一致した。

| 手法 | 対応CPU比 ↓ | 対応wall比 ↓ | 対応ピークRSS比 ↓ |
|---|---:|---:|---:|
| aioi DL | .870 | .776 | 1.003 |
| aioi DTL | .889 | .747 | 1.010 |
| aioi DTLX | .889 | .599 | 1.003 |

前後の同じ入力の比の中央値。CPU比はプロセスのユーザー時間とシステム時間を
合算した値から算出した。0.01秒に丸めた常設CPU記録のため、小さな入力の差は
補助の未丸め計測でも確認した。wall計測のホスト負荷は区間ごとに異なる。

![通常探索と1,000葉の対応CPU比](validation/general-speed-20261113/cpu-ratios.png)

[常設5手法の比較](five_method_comparison.md) ·
[前版との出力照合](validation/general-speed-20261113/standing-equivalence.json) ·
[図PDF](validation/general-speed-20261113/cpu-ratios.pdf)

補助の通常探索84ペアでも、最終尤度・モデル・枝長付き樹・探索軌跡と、
出力されたイベント推定がすべて一致した。HKY/GTRの12ペアはCPU比 .991。
最初の72ペアのCPU比は .982。ここには定速DNAの診断例のほか、Gammaと
FreeRateでの通常探索を含む。CYP81QのLG+R4ではCPU比1.020だった。
[72ペアの実測](validation/general-speed-20261113/cli-summary.json) ·
[HKY/GTRの実測](validation/general-speed-20261113/hky-gtr-summary.json)

Releaseと独立参照のCTest 92件がすべて成功した。枝、トランザクション回復、
大規模ワークスペース、候補樹、末端射影のASan/UBSan 5件も成功した。
[Releaseテスト](validation/general-speed-20261113/release-ctest.txt) ·
[対象ASan/UBSan](validation/general-speed-20261113/sanitizer-ctest.txt) ·
[候補樹](validation/general-speed-20261113/sanitizer-candidates.txt) ·
[末端射影](validation/general-speed-20261113/sanitizer-projection.txt)

## 再実行

両版を同じコンパイラ・BEAGLEでReleaseビルドし、計測フォルダの `base` に
旧版の実行物とライブラリを置く。`profile-cases.json` の入力パスを
登録入力に合わせる。大規模プローブのビルド例は
[省メモリ化の計測](native_tip_compaction_20261111.md) にある。

```sh
python benchmarks/general_speed/replay.py "$WORK" "$AFTER" "$WORK/cli" --repeats 3
python benchmarks/general_speed/replay.py "$WORK" "$AFTER" "$WORK/large" --large --workers 1 --repeats 6
python benchmarks/generax/fair_compare.py --aioi "$AFTER/aioi"
```
