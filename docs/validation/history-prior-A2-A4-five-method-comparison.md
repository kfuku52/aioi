# 5手法の共通比較

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1572 | 11.4344 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1698 | 11.4796 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2270 | 6.5396 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2576 | 6.4967 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7782 | 8.2530 | 0.1788 |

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

入力suite: Frozen 112-input/20-family cohort, all five methods, final A2-A4 default-off inference regression. No new held-out or speed/accuracy superiority claim.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-history-A2-A4/sessions/20261014T214734-93e87a25`


## A2–A4 regression and separate history restoration (2026-10-14)

Final native implementation commit: `9225c43`. All **560/560** fresh inference
runs succeeded (0 reused/imported; no partial, failed, timeout or missing rows).
All five full-precision family RF means equal the preserved A1 study's means.
This is an inference regression check on the frozen cohort, with no new
held-out, speed or accuracy superiority claim. Traceback remains off during
inference timing; history restoration and rendering are separate postprocessing.
Other existing long-running jobs on this host began before this session and
were preserved; CPU/load/thermal conditions are not controlled. These wall
measurements do not establish a speed advantage or an idle-host experiment.

Actual binary SHA-256:
`eee4a8a4738600b4862108614cda8b27a02937bc42d1ff92fc12caf6ba454b74`.
Protocol SHA-256:
`cb2ff1db97cae9f4360e005b3f11eef9bc5c6dea8167cd23a19c0a9c4f9dd058`.
Suite: `benchmarks/generax/fair_history_A2_A4_suite.json`.
Independent audit: 560 inventories/commands/RSS checks, 1,120 independent RF
checks, 336 native schema/budget checks, 224 GeneRax model/rate checks and
5 independent family aggregates all pass.

Saved-state reconstruction on all 112 inputs yields **336/336 aioi histories**
(112 DL, 112 DTL, 112 DTLX), with no failures/timeouts. Each native reconstruction
verifies its saved summed reconciliation score and independently replays its
selected history. The **224 GeneRax histories remain missing** because those
runs explicitly used `--do-not-reconcile`; their 224 emitted inferred trees are
retained. Missing histories are not replaced with an aioi model.

Restoration wall timings are postprocessing measurements with separate timestamps,
commands and binary hashes; load/thermal conditions are not controlled and they
are not a matched-time comparison with inference. The common viewer accepts
these five panels without fitting or optimizing any tree or model. Exact/new
state and legacy input-hash restoration are tested separately.

Historical A1 readout: `validation/history-prior-A1-five-method-comparison.md`;
A0/prior studies and raw caches remain preserved. Evidence:
`validation/history-five-method-audit.json`, `validation/all-history-A2-A4.json`,
`benchmarks/results/fair-history-A2-A4/`, and
`benchmarks/results/all-history-A2-A4/`. No push or publication occurred.
