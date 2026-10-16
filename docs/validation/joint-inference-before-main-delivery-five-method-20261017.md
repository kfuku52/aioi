# 5手法の共通比較

最新native binaryは`2310db79b83c2cd33870d69440566497d70bf09da2cf45bc48dd1b8fde12b064`。
配列枝長のprivate frontier、重複expの削減、独立LU8前進代入の4行blockを採用した。
目的関数・演算順・独立残差・探索/採否/停止基準を維持する。
旧ed7472と全560 metrics、native336件の尤度/推定パラメータ/探索/樹/trace/solver/cache countersがexact。
rate-cache peak byte計上値も全件同じで、差を除外した事例はない。

112入力/20family、560/560 success。partial/failed/timeout/missing/cache-errorは0件。
aioi336件は実新版でfresh、GeneRax224件は2026-10-15 10:58のexact execution keyと全output inventoryを
確認して再利用した。括弧内はlegacy import数。独立auditは560 inventory/RSS/command、1120 RF、
336 native schema/budget/traceを確認した。

c824 full MLとfinite samplerを継続した共有hostの観測で、過去GeneRaxとの因果的速度比は作らない。
[別の全CLI旧新反復測定](joint_inference_performance.md)に配列・枝長・率fitを含む効果を記録した。
完全1000種MLの収束は未確認。前版readoutは`validation/solver-traversal-five-method-comparison-20261016.md`へ保全した。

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
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.1924 | 6.4212 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2210 | 6.3812 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.6788 | 8.1866 | 0.1788 |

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

入力suite: `benchmarks/generax/fair_joint_inference_20261016_suite.json`。凍結112入力/20family、科学条件・予算を維持。
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-joint-inference-20261016/sessions/20261016T234024-cc1f3ae4`

## 別枠：1000種・10000配列の上限付きstress比較

seed2026101505/JC100、同じ生成balanced初期樹/枝長・mapping、単一合成family。
complete observation、初期D=.1/T=.1/L=.2（DL T=0）、1worker/seed0、SPR5/K24、共通wall60秒、
native総評価60000/100rounds、通常root128/inside64MiB。完全ML/今回prefixのquality .75..96、
初期.02/.01/.3、大容量cacheとは別scopeで、一般的な生物学的accuracyを保証しない。

5件全件を表示し、GeneRax DL/DTLはtimeout、aioi DL/DTL/DTLXはpartial。共通0/1、全success0/1。
共通accuracyの順位は計算できない。native3件は実新版でfresh、GeneRax2件は2026-10-15
12:14/12:15のexact execution key/output inventoryを確認して再利用。失敗や上限をsuccess/RF0へ
置換しない。共通wall上限は同じ実消費時間・尤度評価数ではない。

| 手法 | status | wall s | CPU s | process peak MiB | 再利用 |
|---|---|---:|---:|---:|---|
| GeneRax_DL | timeout | 60.033 | 58.35 | 2638.52 | 2026-10-15旧測定 |
| GeneRax_DTL | timeout | 60.173 | 59.06 | 5149.64 | 2026-10-15旧測定 |
| aioi_DL | partial | 16.297 | 16.26 | 850.97 | 今回新規 |
| aioi_DTL | partial | 16.992 | 16.91 | 894.08 | 今回新規 |
| aioi_DTLX | partial | 27.346 | 27.30 | 1004.81 | 今回新規 |

旧ed7472と全status/metrics/eta/objective、native3件の17科学field groups/樹/traceがexact。
rate-cache peak byte計上値も全件同じ。独立auditは5 inventory/RSS/command、3 native schema/budget/traceと
6 RFを確認した。failed/missing/cache-errorは0件。safe ASCII labelsのみlosslessly unquoteしたsourceと
全node/parent/label/lengthの同一性、bitset RF/binary-lifting距離、同じ20000quartets/seed20261023を維持。
元の引用付き入力での2failed/3partialと過去版の結果は元session/readoutに保全する。

suite: `benchmarks/generax/fair_joint_inference_scale_20261016_suite.json`、raw:
`benchmarks/results/fair-joint-inference-scale-20261016/`。全実コマンド/監査hashは
[集約証拠](validation/joint-inference-20261016.json)に保存した。
