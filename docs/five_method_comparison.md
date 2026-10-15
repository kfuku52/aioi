# 5手法の共通比較

最新native binaryは`f869f2e28170fde37f26ab22981ff4d60f776d3cc828eacbc660b4ddb5d070d5`。
112入力/20familyの560件は全てsuccess。aioi336件は新規実行、GeneRax224件は同日10:58の
正確なexecution key/全inventoryを検証して再利用した。負荷・熱状態の一致は保証しない。
f4a1版との全560精度指標、native336×17fields=5712項目、全樹/探索traceが完全一致した。
別大規模panelもnative3×17fields/樹/traceが完全一致し、双方の独立auditを通過した。
通常64MiB inside/raw・128MiB rootでの比較で、今回のη非依存cherry共有は大容量設定だけで有効。
同容量7GiB root/1GiB insideの別測定は実η探索2根/3対応反復で時間比中央値.771831、RSS中央値
2286141440→1988902912 bytes。全MLの速度・完全収束を示す数値ではない。
旧readoutは`validation/full10k-ml-postorder-five-method-comparison.md`等に保全した。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.0810 | 0.0353 | 0.1596 | 11.4367 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0461 | 0.0192 | 0.1683 | 11.4816 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2406 | 6.3952 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2778 | 6.3708 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.8460 | 8.2409 | 0.1788 |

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

入力suite: Actual f869f2e2 executable: eta-independent cherry memoization only with inside cache greater than64MiB. Ordinary default64MiB inside/128MiB root behavior preserved. Frozen112-input/20-family regression with actualf4a1dc80 executable, direct public postorder recursion preserving child order/vector capacity. Prior metadata/lifetime/slab and explicit cache controls retained; default64MiB inside and128MiB root. Scientific search/timing epoch unchanged; full1000/10000 ML and explicit8GiB cache scope reported separately.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-full10k-cherry-20261015/sessions/20261015T151024-6d72cd45`

## 別枠：1000種・10000配列の上限付きstress比較

同じ1000種/10000遺伝子・JC100、seed2026101505、生成したbalanced初期樹/枝長を5手法で共有する。
単一の合成familyで、一般的な生物学的精度を保証しない。complete observation、初期D=.1/T=.1/L=.2
（DL T=0）、1 worker、seed0、SPR5/K24、共通wall60秒、native総評価60000/100rounds。
完全ML実行の検出確率.75..96/初期.02/.01/.3/大容量設定とは別scope。通常64/128MiBを使う。

全5件が記録され、GeneRax DL/DTLはtimeout、aioi DL/DTL/DTLXはpartial。共通0/1、全success0/1。
accuracyの共通順位は計算できない。native3件はf869f2e2版で新規実行。GeneRax2件は同日12:14/12:15
測定の完全に同じexecution key/全inventoryを検証して再利用した。負荷・熱状態の一致は保証しない。
失敗/上限/timeoutをsuccessやRF=0へ置き換えない。これは同じwall上限であり、実消費時間/評価回数は同一でない。

| 手法 | status | wall s | CPU s | process peak MiB | 再利用 |
|---|---|---:|---:|---:|---|
| GeneRax_DL | timeout | 60.033 | 58.35 | 2638.52 | 12:14/12:15旧測定 |
| GeneRax_DTL | timeout | 60.173 | 59.06 | 5149.64 | 12:14/12:15旧測定 |
| aioi_DL | partial | 30.981 | 26.35 | 882.58 | 新規 |
| aioi_DTL | partial | 29.165 | 26.03 | 915.67 | 新規 |
| aioi_DTLX | partial | 39.753 | 38.49 | 1137.91 | 新規 |

独立auditは5 inventory/RSS/commands、3 native schema/budget/trace、6 RFを検査した。
sourceは`full10k-scale-compatible-20261015-source/`、suiteは
`benchmarks/generax/fair_full10k_scale_cherry_20261015_suite.json`、rawは
`benchmarks/results/fair-full10k-scale-cherry-20261015/`に保存する。

元の引用付きNewickではGeneRax2failed/native3partialだった。safe ASCII labelだけをunquoteした別入力で、
全node/parent/label/lengthの同一性を独立に確認し、compatibility amendmentを保存した。旧入力を改変しない。
旧1964版の2timeout/3partial、元の2failed/3partialも元session/cacheと過去readoutへ保全している。

大規模集計は全葉対距離表を作らず、bitset RFとbinary-lifting LCAで同じ20000 quartets/seed20261023を
評価する。独立BFS/tupleとの31988距離、16metric records、10000-tip self/cross-root-swapを含む3 testsを
通過した（test process peak118013952 bytes）。これはnativeのRSS削減とは別processである。
