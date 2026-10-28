# 0.1.27-dev delivery checks (2026-10-29 JST)

公開前mainは`57670f94d4bc2aec668311aa9eae6cab9502b4d7`。検証済みlocal commit `27994ede`の件数上限判定修正とGCC test寿命修正を公開する。
今回の製品source差分はCMake/CLI/JSON/history/traceの0.1.27-devへの版表記更新だけで、検証済みcommitと版表記を正規化した全native sourceが一致する。仕様0.3.0、schema0.1.0は維持。
3つの追加cache prototypeは採用しない。[元の比較・全失敗・打切り・出力形式の制限](efficiency_three_20261028.md)を保持する。

## Delivery checks

既存`benchmarks/large_aa_full_20261023/delivery.py`でReleaseとscalarを検査。既存publication wrapperと同じmacOS用CMake/CTest設定でASan/UBSanを実行した。

| 検査 | 成功/予定 |
|---|---:|
| release_native | 79/79 |
| release_with_reference | 99/99 |
| scalar_native | 79/79 |
| sanitizer_native | 79/79 |

インストール済み実行物で空PATHのversion/help/models/resources/validate/evaluate/inferおよび保存history/document/traceの版契約を確認。原bundleとmanifestの22ファイルは固定mainとbyte一致。
ローカルはApple M2 Max/macOS。LeakSanitizerは無効で、Linux LSan成功は主張しない。Linuxのnative/referenceとdetect_leaks=1のsafetyは変更していないpush後のGitHub Actionsで別確認する。

## Versioned inference checks

50種/100配列/100DNA sites、JC、128MiBのDTL・DTLXを最終実行物で各1回実行し、両方正常完了・strict schema・最終dense調停検算を通過。
2026-10-28 JSTの固定した修正版出力との科学項目・樹・探索traceが版正規化後に一致。これは版更新の回帰検査で、新しい速度倍率の推定ではない。5.5倍/2.8倍という前日の独立確認を再計時したとは扱わない。

## Fresh five-method comparison

既存112入力/20family、DNA JC、CPU1、各1反復、60秒wall、aioi500000評価、RAM上限指定なし。全5手法を最終0.1.27-dev実行物で新しく比較し、過去timingをimport/reuseしていない。
同じwall上限は同じ消費時間・CPU・評価数ではない。wall/RSS/RFはfamily内で平均し、family間を等重みで集計する。この常設比較と128MiB DNA50のcache効果を分け、大きいAA完全推論の速度優位へ外挿しない。

| 手法 | 状態/予定 | family平均wall秒 | peak MiB | normalized RF |
|---|---|---:|---:|---:|
| GeneRax_DL | {'success': 112} / 112 | 0.1749 | 11.27 | 0.129993 |
| GeneRax_DTL | {'success': 112} / 112 | 0.1816 | 11.31 | 0.098071 |
| aioi_DL | {'success': 112} / 112 | 0.2863 | 6.68 | 0.133551 |
| aioi_DTL | {'success': 112} / 112 | 0.2927 | 6.68 | 0.104577 |
| aioi_DTLX | {'success': 112} / 112 | 0.8987 | 8.31 | 0.086614 |

560/560成功、reuse0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。全560 execution key/inventory/row、1120 RF、336 native JC/schema/final-DTLを独立監査し、前日の修正版との336 native科学出力・樹・traceも版正規化後に一致。
全source/binary/依存物SHA、command、状態分母と限界は[検証記録](validation/efficiency-publication-20261029/summary.json)。rawはデータcheckoutの`benchmarks/results/efficiency-publication-20261029/`に保存。
この文書はpush前検証であり、remote更新・CI結果は実行後に別途確認する。
