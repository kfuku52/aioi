# 5手法の共通比較

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 336、全手法successの組 336。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 336 / 0 / 0 | 0 (0) | 0.0875 | 0.0367 | 0.1561 | 11.4190 | — |
| GeneRax_DTL | 336 / 0 / 0 | 0 (0) | 0.0810 | 0.0356 | 0.1607 | 11.4492 | — |
| aioi_DL | 336 / 0 / 0 | 0 (0) | 0.0882 | 0.0377 | 0.2324 | 6.0598 | — |
| aioi_DTL | 336 / 0 / 0 | 0 (0) | 0.0878 | 0.0384 | 0.2789 | 6.0893 | — |
| aioi_DTLX | 336 / 0 / 0 | 0 (0) | 0.0923 | 0.0397 | 0.7971 | 7.5402 | 0.1976 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 24 | 0.0227 | 0.0227 | 0.0227 | 0.0227 | 0.0227 |
| DTLX | 192 | 0.0487 | 0.0345 | 0.0516 | 0.0324 | 0.0276 |
| MSC | 24 | 0.2615 | 0.2712 | 0.2615 | 0.3115 | 0.3558 |
| pure-X1 | 96 | 0.0558 | 0.0423 | 0.0534 | 0.0399 | 0.0279 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: 0.0007, [-0.0041, 0.0064] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0068, [-0.0178, 0.0338] (20 families)
- aioi_DTLX − aioi_DTL: 0.0045, [-0.0058, 0.0173] (20 families)

入力suite: Fresh full-ML optimization cohort, seed2026122301 after product/source freeze:112 inputs/20 families; DL/pure-X1/DTLX/MSC; all five methods on every input.
測定は各入力3反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-full-ml-fresh/sessions/20261014T120715-b3a1cfac`

## 未使用cohort・全status・大規模条件との区別

2026-10-14 JST。source／binary／libraries凍結後、seed2026122301で生成した
DL4／pure-X1 4／DTLX8／MSC4の20family。全112入力・全5手法・3反復を新規測定し、
過去timing再利用0。metadataだけで採用し、精度から入力や方法を選ばない。
各手法336実行、共通組336は入力×反復数で、独立family数20とは異なる。

| 手法のstatus | success | partial | timeout | failed | late-output | missing | unavailable | cache-error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| GeneRax_DTL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DTL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DTLX status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

3循環反復であり、5反復の完全なposition均衡ではない。
DTLX−DTLの全体RF差は+0.0045、探索的95%CI[-0.0058,0.0173]。
DTLX生成／pure-X1でのRFは低いが、MSC controlでは高く、全条件での優位は示せない。
MSCのη真値は未定義、DTLXのηMAEはknown-η16familyを等重みで集計する。
DTL率の単位はツール間で違い、この表では共通率誤差を捏造しない。

別の1000種・1000葉modulo7／JC100site／3配列反復の全ML60秒panelは、
旧新版とも3/3 timeout、完遂0/3。verified出力がなく、RF・η／率誤差はNA。
同評価数の60000途中返却と固定率η=.3の1997根補助比較を、全パラメータ収束の代わりに数えない。
新旧nativeの同実評価数／precision／memory／完遂率は[大規模報告](full_ml_scaling.md)に掲載する。
この5手法cohortは小さい未使用familyであり、1000/1000 acceptanceの証拠ではない。

[独立RF・schema・RSS・hash検証](validation/full-ml-five-independent-verification.json)では
1680 cache inventories／commands／RSS、1008 native schema／予算／trace、
DendroPy3360 RF、5family平均を確認した。
原本bundle・SHA manifestと旧raw測定を保持し、前回5手法表も
[保存版](validation/full-ml-prior-five-method-comparison.md)とGit履歴に残す。
