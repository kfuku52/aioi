# 調停DPの再計算・キャッシュと推論全体（2026-10-27）

容量拡大で全体時間の短縮を再現した。7入力の等重み幾何平均でDTLは4.49%、DTLXは5.87%短縮。
一方、peak RAMは最大約2倍で、元のRAM採用基準を満たさない。既定容量は変更せず、明示設定として結果を示す。
率スコア保持数の拡大は独立確認でDTL0.33%、DTLX0.35%短縮に留まり、初回の大きい改善幅は再現しなかった。
根・η内の重複評価削減も初回の全体時間基準を満たさず、コード試作は製品へ採用していない。

既存の未commit作業を含むソースを固定し、同じ入力・探索条件でDTL/DTLXを比較した。
製品への採用判定は推論全体の時間・RAM・出力一致を使う。固定DPの倍率から全体時間を推定していない。

全比較はDNA JC、complete observation（quality fileは渡さない）、ML、all roots、SPR5/K24、seed0、CPU1。
7入力は既知の小規模6入力と50種・100配列の1入力であり、独立した生物学的精度cohortではない。

## 初回比較

| 候補 | DTL wall比 | DTLX wall比 | 最大cell peak-RSS比 |
|---|---:|---:|---:|
| 根・η内の同一スコア再利用 | 1.0796 | 1.0138 | 1.026 |
| 率スコア512→4096件 | 0.9828 | 0.9203 | 1.039 |
| root/inside128/64→512/256 MiB | 0.9744 | 0.9124 | 1.989 |
| 全候補の組合せ | 1.0511 | 0.8594 | 1.830 |

全280枠の状態は`{'success': 280}`。失敗・partial・timeout・missingは0。
比は新/基準。7入力を等重みとし、各入力の対応時間比のlog平均から算出する。
初回は各cell/model/configにwarmup1回と計時3回。短い実行の揺れも除外しない。

## 独立した確認試験

率スコア案と容量拡大を別々に新規実行した。初回baseline中央値が0.25秒未満のcell/modelは35対、それ以外は7対。
各組に新規warmup1対を置き、全7入力・両モデルを維持する。速度や精度による入力除外、outlier除去はない。

| 候補 / モデル | 計時対 | 完走 / 同一出力 | wall比 | 最大cell wall比 | 最大cell RSS比 | 元の採用基準 |
|---|---:|---:|---:|---:|---:|---|
| root/inside128/64→512/256 MiB / DTL | 133 | 133 / 133 | 0.9551 | 1.0065 | 1.756 | fail |
| root/inside128/64→512/256 MiB / DTLX | 49 | 49 / 49 | 0.9413 | 1.0021 | 1.997 | fail |
| 率スコア512→4096件 / DTL | 133 | 133 / 133 | 0.9967 | 1.0104 | 1.017 | fail |
| 率スコア512→4096件 / DTLX | 49 | 49 / 49 | 0.9965 | 1.0045 | 1.030 | fail |

元の基準はモデルごとの3%以上短縮、各cellの時間悪化5%以内、peak RSS増加15%以内、全対完走・科学出力一致。
初回の基準未達と確認結果を別に保持する。率スコア案には既存のincumbent除外・ordered mapped topology・exact rate/η bits規則を残した。
容量指定はバイト数とentry上限の両方を増やす。これらの予算はprocess RSSの上限ではない。

## 典型50種・100配列

| 候補 / モデル | 基準秒 | 候補秒 | 基準 / 候補 peak MiB |
|---|---:|---:|---:|
| root/inside128/64→512/256 MiB / DTL | 2.313 | 2.046 | 23.58 / 41.62 |
| root/inside128/64→512/256 MiB / DTLX | 7.187 | 6.739 | 30.95 / 56.06 |
| 率スコア512→4096件 / DTL | 2.102 | 2.102 | 23.42 / 23.14 |
| 率スコア512→4096件 / DTLX | 7.194 | 7.168 | 30.53 / 31.34 |

時間とRSSはそれぞれの中央値。上の対応比は、これらの中央値の商とは別の統計量である。

## 再計算の削減を示す別診断

50/100で計時を有効にした別実行のdtl_joins counterを示す。通常実行との時間比には使わない。

| モデル | 基準のjoin数 | 根・ηの再利用案 | 容量拡大 |
|---|---:|---:|---:|
| DTL | 390636 | 390636 | 224247 |
| DTLX | 1929195 | 1929195 | 1543138 |

容量拡大は実際のjoin数を減らした。根・ηの重複試行は、この50/100診断ではjoin数が変わらなかった。
これは、削減した重複呼出しが既にnumeric cacheで処理されていたことと整合する。評価budgetの課金は全候補で維持した。

## 大規模の打切り試験

| 入力 / モデル / 容量 | 状態 | 観測wall秒 | 打切りまでのpeak MiB |
|---|---|---:|---:|
| scale:s200-g500 / DTL / baseline | timeout | 60.011 | 78.28 |
| scale:s200-g500 / DTL / capacity | timeout | 60.021 | 139.64 |
| scale:s200-g500 / DTLX / baseline | timeout | 60.006 | 75.62 |
| scale:s200-g500 / DTLX / capacity | timeout | 60.011 | 139.61 |
| scale:s1000-g10000 / DTL / capacity | timeout | 60.019 | 808.77 |
| scale:s1000-g10000 / DTL / baseline | timeout | 60.017 | 451.77 |
| scale:s1000-g10000 / DTLX / capacity | timeout | 60.023 | 807.58 |
| scale:s1000-g10000 / DTLX / baseline | timeout | 60.017 | 471.17 |

全8枠: `{'timeout': 8}`。同じbaseline binaryを使い、全コマンド60秒、各1反復。
時間切れは打切りであり、完了時間や完了までのpeak RSSを示さない。進捗の到達段階・仕事量も同一とは限らない。
200/500のDTLXでは60秒内の進捗はη=0 boundaryの初期探索であり、正のηの固定DPを速くしてもこのprefixの完走は保証できない。

## 共通5手法の更新

| 方法 | 状態 | family平均wall秒 | family平均peak MiB | RF |
|---|---|---:|---:|---:|
| GeneRax_DL | {'success': 112} / 112 | 0.1757 | 11.26 | 0.129993 |
| GeneRax_DTL | {'success': 112} / 112 | 0.1830 | 11.31 | 0.098071 |
| aioi_DL | {'success': 112} / 112 | 0.2880 | 6.73 | 0.133551 |
| aioi_DTL | {'success': 112} / 112 | 0.2943 | 6.74 | 0.104577 |
| aioi_DTLX | {'success': 112} / 112 | 0.9055 | 8.39 | 0.086614 |

既存112入力・20family・全5手法の560枠をactual baseline binaryで新規実行し、旧timingの再利用は0。
回帰suiteは60秒wall・500000評価。上の性能比較は120秒wall・10^9評価であり、同じ消費時間・評価数・停止規則を意味しない。
異なるsuiteや以前のbinaryとの時間比を最適化効果に使わない。

## 正しさ・再現と制限

- baselineのordinary Release CMake buildとnative CTest71/71。各コード候補で関連7 native test、η候補2本で40境界caseとdeadlineを通過。
- 全科学JSON、最終樹、search trace、評価数、停止理由を照合。argv/build commit、wall/RSS、列挙済みcache/solve counterだけを除外し、別途保存した。
- 全出力inventory、入力hash、frozen source、original bundleを監査。MLの最終調停は通常の独立dense検証を通る。
- 確認runnerは同名run.py衝突で推論開始前に2回停止した。明示file importへ修正し、failed runnerと修正を保存。推論の失敗や計時反復へ混ぜない。
- prototypeを製品へ採用していないため、prototypeの新規reference/sanitizer全suiteは実行していない。製品のモデル・探索・停止規則・既定容量は変更していない。
- Apple M2 Max/macOS27.0.1/AppleClang21、CPU1。共通lockで直列化したが、別の長時間CPU1解析が同じhostで継続しており、静穏な専用hostの測定ではない。
- 既知の短いDNA JC入力に限る。AA、長い配列、独立した生物学的精度、大規模MLの完遂への一般化は未検証。

[再現手順](../benchmarks/dp_reuse_cache_20261027/README.md) · [集計とraw receipt hash](validation/dp-reuse-cache-20261027/summary.json) · [計時ONの別診断](validation/dp-reuse-cache-20261027/profiles.json)。
全rawと失敗履歴は`benchmarks/results/dp-reuse-cache-20261027/`に保持する。
