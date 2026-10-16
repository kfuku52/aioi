# 5手法の共通比較

最新native binaryは`afa66a207a70413a2e197c854f7cb55e9386485f79250bc2cf87b2ab735bc217`。
候補の変更祖先に沿ったDP plan更新、根の差分向き付け、SPR shape差分更新と空memo再利用を実装した。
112入力/20familyで560/560 success。partial/failed/timeout/missing/cache-errorは0件。
aioi336件は2026-10-16新規実行、GeneRax224件は2026-10-15 10:58のexact execution keyと
全output inventoryを確認して再利用した。括弧内はlegacy import数であり、再利用した測定の古さではない。

旧c824版と全560 accuracy metrics、native336件の尤度・探索・樹・trace・solver/counterがexact。
17 field groupsのうち`parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes`だけは新しい
scratch/object計上値が増えるため個別に記録し、それ以外の差（cache eviction数を含む）は許容していない。
独立監査は560 inventory/RSS/commands、1120 RF、336 native schema/budget/traceを確認した。

現在のc824 full MLとfinite samplerを停止・再起動せずに測定した。通常root128/inside64MiBを維持。
新nativeと旧GeneRaxの測定日・負荷は異なるため、この表から因果的な速度比を作らない。
速度は同時期に旧新をserial交互測定した[固定候補の対応比較](dp_reuse_performance.md)に記録する。
full MLは元のc824 binary/libraryで継続し、完全収束は未確認。旧b787/f4はhost rebootで中断済み。
前版readoutは`validation/progress-logging-five-method-comparison-20261016.md`へ保全した。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | cache再利用（legacy import） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.0810 | 0.0353 | 0.1596 | 11.4367 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0461 | 0.0192 | 0.1683 | 11.4816 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.1995 | 6.4530 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2322 | 6.4273 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7245 | 8.0580 | 0.1788 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 8 | 0.0147 | 0.0147 | 0.0147 | 0.0147 | 0.0147 |
| DTLX | 64 | 0.1094 | 0.0574 | 0.1078 | 0.0511 | 0.0322 |
| MSC | 8 | 0.0885 | 0.0288 | 0.0692 | 0.0635 | 0.0635 |
| pure-X1 | 32 | 0.0832 | 0.0721 | 0.0769 | 0.0635 | 0.0514 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: -0.0057, [-0.0140, 0.0000] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0027, [-0.0085, 0.0157] (20 families)
- aioi_DTLX − aioi_DTL: -0.0100, [-0.0177, -0.0034] (20 families)

入力suite: `benchmarks/generax/fair_dp_reuse_20261016_suite.json`。凍結112入力/20family、科学条件・予算を維持。
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-dp-reuse-20261016/sessions/20261016T175416-542d269f`

## 別枠：1000種・10000配列の上限付きstress比較

seed2026101505、JC100、全5手法に同じ生成balanced初期樹/枝長・mappingを渡す。
単一の合成familyであり、一般的な生物学的accuracyを保証しない。complete observation、初期
D=.1/T=.1/L=.2（DL T=0）、1 worker/seed0、SPR5/K24、共通wall60秒、native総評価60000/100rounds。
完全MLのquality .75..96/初期.02/.01/.3/大容量cacheとは別scopeで、通常128/64MiBを使う。

5件すべて記録した。GeneRax DL/DTLはtimeout、aioi DL/DTL/DTLXはpartial。共通0/1、全success0/1。
共通accuracyの順位は計算できない。native3件は今回のafa66版で新規実行、GeneRax2件は
2026-10-15 12:14/12:15の完全に同じexecution key/output inventoryを検査して再利用した。
失敗や上限をsuccess/RF0へ置き換えない。共通wall上限であり、実消費時間や評価回数の一致ではない。

| 手法 | status | wall s | CPU s | process peak MiB | 再利用 |
|---|---|---:|---:|---:|---|
| GeneRax_DL | timeout | 60.033 | 58.35 | 2638.52 | 2026-10-15旧測定 |
| GeneRax_DTL | timeout | 60.173 | 59.06 | 5149.64 | 2026-10-15旧測定 |
| aioi_DL | partial | 23.050 | 22.96 | 838.16 | 2026-10-16新規 |
| aioi_DTL | partial | 23.615 | 23.58 | 852.20 | 2026-10-16新規 |
| aioi_DTLX | partial | 37.808 | 37.66 | 899.73 | 2026-10-16新規 |

旧c824と全status/metrics/eta/objective、native3件の17 field groups/樹/traceがexact。
working-memory byte fieldの差は検証集約へ個別に記録した。
独立auditは5 inventory/RSS/commands、3 native schema/budget/trace、6 RFを確認した。
failed/missing/cache-errorは0件。sourceは`full10k-scale-compatible-20261015-source/`、suiteは
`benchmarks/generax/fair_dp_reuse_scale_20261016_suite.json`、rawは
`benchmarks/results/fair-dp-reuse-scale-20261016/`。

元の引用付きNewickでのGeneRax2failed/native3partial、safe ASCII labelsだけをlosslessly unquote
した旧1964/b787/c824版の2timeout/3partialは、元session/cacheと過去readoutへ保全している。
元入力を改変せず、全node/parent/label/lengthの同一性を独立確認したcompatibility amendmentを使う。
大規模reportのbitset RF/binary-lifting距離、同じ20000 quartets/seed20261023の既検証実装も維持した。
