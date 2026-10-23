# 5手法の共通比較

2026-10-23、最終0.1.4-dev実バイナリ
`9bd98ddfb759237ededd15e85640b8e6f763db9c0f239a1277f452df411ca532`で再測定。
掲載用とREADME既定の2panelを、それぞれ112入力・20独立family・全5手法で更新した。
各560/560、計1120/1120がsuccess。partial/failed/timeout/missing/cache-errorは全て0、
旧実行の再利用・importも0。異なる2cohortを同一視せず、手法を精度で選別していない。

各入力はwall60秒、CPU1、DNA JC、ML、同じ種樹・配列・mapping・初期木。
SPR5/K24、native総評価500000（探索用は29回分を予約）/100rounds。
初期D=.1/L=.2/T=.1（DLはT=0）、GeneRax履歴復元とaioi根supportはoff。
率の意味・origin/ascertainment・停止規則はツール間で異なり、実消費時間・評価回数は揃わない。
時間は共有M2 Max上の各入力1反復で、今回の高速化の因果効果は別の対応付きAA試験で判定する。

## 掲載panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.0810 | 0.0353 | 0.1649 | 11.4364 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0461 | 0.0192 | 0.1768 | 11.4839 |
| aioi_DL | 112 / 0 / 0 | 0.0753 | 0.0330 | 0.2390 | 6.5254 |
| aioi_DTL | 112 / 0 / 0 | 0.0488 | 0.0217 | 0.2742 | 6.5221 |
| aioi_DTLX | 112 / 0 / 0 | 0.0388 | 0.0170 | 0.7857 | 8.1656 |

[独立監査](validation/sequence-kernels-five-published-verification.json)。

## README既定panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.1300 | 0.0628 | 0.1797 | 11.2598 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0981 | 0.0466 | 0.1871 | 11.3105 |
| aioi_DL | 112 / 0 / 0 | 0.1336 | 0.0667 | 0.3159 | 6.7119 |
| aioi_DTL | 112 / 0 / 0 | 0.1046 | 0.0510 | 0.3172 | 6.7450 |
| aioi_DTLX | 112 / 0 / 0 | 0.0866 | 0.0426 | 0.9447 | 8.3123 |

[独立監査](validation/sequence-kernels-five-default-verification.json)。

各panelで560の実行key/inventory/command、1120のRF、336のnative schema/trace/独立JC尤度と
336の新規固定状態replayを監査し、全て通過した。原仕様bundle21ファイルのSHA-256も一致。
このDNA比較からAA・巨大familyの精度順位は主張しない。XはX1不一致モデルでありMSCと同一視しない。

入力・上限・全status・suiteは[登録protocol](validation/sequence-kernels-20261023-protocol.json)、
高速化と大規模検証は[性能検証](sequence_kernel_performance_20261023.md)を参照。
従前の表、条件別RF・探索的bootstrap、1,000種・10,000配列stress比較と旧時間の再利用条件は
[0.1.4以前の記録](validation/sequence-kernels-before-0.1.4-five-method-20261023.md)へ全文保存した。
測定条件と日付が異なる旧時間を、新規の対応付き測定として扱わない。
