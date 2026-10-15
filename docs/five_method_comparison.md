# 5手法の共通比較

最終native binaryは`1964aedc8d9d5122045ad512d990bad36651fd65252dc84cfe004332081dcb23`。
112入力/20familyの560件は全てsuccess。aioi336件を新規実行し、GeneRax224件は同日10:58の
正確なexecution keyと全出力inventoryを検証して再利用した。測定時の負荷・熱状態の一致は保証しない。
旧版との560件全精度指標、native336件×17fields=5712項目、全樹/探索traceの一致を確認した。
独立auditは560 inventory/RSS/commands、224 GeneRax model/rates、336 schema/budget/trace、
1120 RFと5family meansを検査した。過去readoutは`validation/full10k-ml-prior-five-method-comparison.md`に保全。
1000種/10000配列の完全ML停止は現在確認中で、この112入力の結果から収束を主張しない。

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
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2105 | 6.4027 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2399 | 6.3558 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7526 | 8.1440 | 0.1788 |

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

入力suite: Frozen 112-input/20-family regression after full10k ML metadata, retained sequence scratch, stable tip keys, certified-solve overwrite and early workspace release; all search/model contracts unchanged. Large convergence attempts reported separately. Fixed-width native node rows share owned slabs; local frozen source 1964aedc, RSS and convergence reported separately.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-full10k-ml-final-20261015/sessions/20261015T115750-ef61c220`

## 別枠：1000種・10000配列の上限付きstress比較

seed2026101505のJC100、単一の生成balanced入力を全5手法へ渡した。開始樹は生成樹でNJではない。
全種検出1/初期D=.1/T=.1/L=.2（DL T=0）、60s wall/1 worker、native総60000。主ML収束実行の
検出確率・初期率・評価上限とは異なる。1 synthetic familyで一般的な精度や優劣を推定しない。
入力は`fair_full10k_scale_compatible_20261015_suite.json`で明示した。安全な英数字labelの引用符だけを
外し、親子関係・label・根・枝長の完全一致を検査した。元の引用付き入力での2failed/3partialも保存し、
GeneRax rooted parserで種樹を読めなかったことを記録する。2s parser probeは測定/精度の母数に入れない。

| 手法 | status | wall s | process peak MiB | counted native trials |
|---|---|---:|---:|---:|
| GeneRax_DL | timeout | 60.033 | 2638.52 | — |
| GeneRax_DTL | timeout | 60.173 | 5149.64 | — |
| aioi_DL | partial | 25.533 | 886.12 | 59984 |
| aioi_DTL | partial | 27.138 | 912.17 | 59990 |
| aioi_DTLX | partial | 38.322 | 1146.47 | 59995 |

5行全てfresh、GeneRax2timeout/native3partial、共通組0/1、全success組0/1。
missing/failed/unavailable0。timeoutをRF0や未検証incumbentへ置換しない。各partialも未収束。
異なるmodelのraw joint尤度を横断順位に使わない。共通wall上限は同じ消費時間・同じ評価数ではない。
実行・出力・resourceの独立auditを通過した。タイムアウト/partialの個別resourceは上表で示し、
共通組のRF・平均時間・RSSは母数0のため定義しない。

大規模集計は全葉対距離を保持せず、bitset RFと共通祖先による距離queryで元と同じ20000 quartet/seedを
評価する。独立BFS/tuple計算との31988距離、16metric record、10000-tip self/cross-root-swapを含む
3 testsを通過。テストprocessのpeak RSS118013952 bytes、約2.56s（診断値、native速度測定とは別）。
