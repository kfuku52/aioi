# 配列尤度の反復計算を削減（2026-10-26）

0.1.17-devでは、モデルの固有基底をモデル更新tokenで再利用し、枝の距離が0の評価を厳密な単位行列の対角和で計算する。
モデル変更時に基底を再構築し、返すprofileは独立したsnapshotを保持する。正rate・長さ0で必要な微分は従来どおり計算する。
追加配列6400 bytesと8-byte tokenをbackendごとに保持する。

## 完了推定の対応比較

比較元はmain `989f37b2968d18d1ba234b8561191229efc58194`。controlにも同じversion metadataを設定し、2件の機能差分を比較した。
Apple M2 Max/64GiB、macOS27.0.1、Apple Clang21、Release C++20、pinned CPU BEAGLE、1thread。
共有hostの無関係な負荷は停止しておらず、関連build/test/計時は共通lockで直列化した。

8遺伝子・8種・128siteのAA prefixと固定DNA射影を使う関連6条件。独立した6家族の精度試験ではない。
ML、root固定、NNI/K8、100rounds、探索指定499971（総枠500000）、seed0。
各条件1組warmup後7組をAB/BA交互順序で実行した。独立確認ではcontrol中央値0.25秒未満の条件を21組とする事前規則を使う。
初回96/96、確認96/96が正常完了。出力、樹形、パラメータ、探索trace、評価回数は一致。
wall比の条件間幾何平均は初回0.859806、確認0.858874（約14.1%短縮）。

| 条件 | control wall中央値 秒 | new wall中央値 秒 | 対応組wall比 | 対応組RSS比 |
|---|---:|---:|---:|---:|
| dna-gtr-i-none | 0.2760 | 0.2727 | 0.9880 | 1.0180 |
| dna-gtr-i-dl | 0.3141 | 0.3085 | 0.9807 | 1.0097 |
| aa-lg-i-none | 1.0361 | 0.8435 | 0.8131 | 1.0125 |
| aa-lg-i-dl | 1.2772 | 1.0229 | 0.7994 | 1.0015 |
| aa-lg-control-none | 0.8419 | 0.6561 | 0.7822 | 1.0147 |
| aa-wag-i-none | 1.0300 | 0.8392 | 0.8148 | 0.9985 |

比は各対応組の比の中央値で、別々の秒中央値の商とは異なる。失敗・partial・timeout・missing各0、除外0。
主な短縮はAA条件にあり、最大規模やx86の速度向上を主張しない。

## 公開前の検証

既存の`benchmarks/large_aa_full_20261023/delivery.py release`を実行し、native64/64、reference有効79/79、install、installed version contractが通過。
SIMD-OFFも64/64とinstall/version contractが通過。CIと同じDebug-O1設定のASan/UBSanも64/64通過。
macOSで未対応のLSanは無効で、LinuxのASan/UBSan/LSanはpush後の既存CI対象。
移設したinstalled nativeの空PATH下version/resources/DNA/AA推定も通過した。
元bundle21ファイルとSHA manifestを保持した。ネイティブ通常buildはPython referenceを無効にする。
5手法は全560/560正常、112/112共通入力・20family、reuse/import0で、独立監査も通過した。
[共通比較](five_method_comparison.md)の各入力1反復の回帰表であり、手法間の速度優越性を示すものではない。

前の公開準備後にmainが更新されたため、その変更を保持して新しいcontrol/candidateを構築し直し、本表の全検証と計時を新規実行した。
以前のraw記録は保存し、本表の計時には流用していない。
最初の移設確認driverはversion文字列の追加メタデータを考慮せず停止した。元ログを保持し、既存CLI形式を検査するdriverで移設確認を再実行した。
製品ソースと通常・参照試験は変更・再実行していない。

[公開前統合receipt](validation/sequence-performance-20261026/delivery.json) ·
[Release receipt](validation/sequence-performance-20261026/release.json) ·
[native](validation/sequence-performance-20261026/release-native.log) ·
[reference](validation/sequence-performance-20261026/reference.log) ·
[sanitizer](validation/sequence-performance-20261026/safety.log) ·
[対応比較](validation/sequence-performance-20261026/cli-confirmation-summary.json)。
