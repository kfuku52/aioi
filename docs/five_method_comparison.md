# 5手法の共通比較

2026-10-23、最終0.1.5-dev実バイナリ
`ec631eaf8c61b34ee43d76511ccfb8e5706b1d17fc38fd25dcd9d0cc57447872`で再測定。
掲載用とREADME既定の異なる2panelを、各112入力・20独立family・全5手法で更新した。
各560/560、計1120/1120がsuccess。partial/failed/timeout/missing/cache-errorは全て0、
旧実行の再利用・importも0。手法を精度で選別していない。

各入力はwall60秒、CPU1、DNA JC、ML、同じ種樹・配列・mapping・初期木。
SPR5/K24、native総評価500000（探索用は29回分を予約）/100rounds。
初期D=.1/L=.2/T=.1（DLはT=0）、GeneRax履歴復元とaioi根supportはoff。
率・origin/ascertainment・停止規則はツール間で異なり、消費時間・評価回数は揃わない。
時間は共有M2 Max上の各入力1反復で、今回の高速化の因果効果は別の対応付き試験で判定する。

## 掲載panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.0810 | 0.0353 | 0.1698 | 11.4383 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0461 | 0.0192 | 0.1747 | 11.4836 |
| aioi_DL | 112 / 0 / 0 | 0.0753 | 0.0330 | 0.2397 | 6.5444 |
| aioi_DTL | 112 / 0 / 0 | 0.0488 | 0.0217 | 0.2714 | 6.5318 |
| aioi_DTLX | 112 / 0 / 0 | 0.0388 | 0.0170 | 0.8010 | 8.3126 |

[独立監査](validation/native-workspace-five-published-verification.json)。

## README既定panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.1300 | 0.0628 | 0.1741 | 11.2555 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0981 | 0.0466 | 0.1818 | 11.3039 |
| aioi_DL | 112 / 0 / 0 | 0.1336 | 0.0667 | 0.3130 | 6.7056 |
| aioi_DTL | 112 / 0 / 0 | 0.1046 | 0.0510 | 0.3153 | 6.7252 |
| aioi_DTLX | 112 / 0 / 0 | 0.0866 | 0.0426 | 0.9352 | 8.4053 |

[独立監査](validation/native-workspace-five-default-verification.json)。

各panelで560の実行key/inventory/command、1120のRF、336のnative schema/trace/独立JC尤度と
336の新規固定状態replayを監査し、全て通過した。原仕様bundle21ファイルのSHA-256も一致。
全1120行のRF/quartet/root指標は共有前候補と一致し、共有前候補も0.1.4-devと一致する。
このDNA比較は1000配列未満の従来経路を使う。巨大データの共有経路の数学・精度をこれだけで認定しない。
XはX1不一致モデルでありMSCと同一視しない。

入力・suite・上限・全statusは[登録protocol](validation/native-workspace-20261023-protocol.json)と
[共有経路の適用protocol](validation/native-workspace-final-20261023-protocol.json)、
個別の高速化・巨大データ・未採用実験は[性能検証](native_workspace_performance_20261023.md)を参照。
[0.1.4-devの従前表](validation/native-workspace-before-0.1.5-five-method-20261023.md)を全文保存した。
共有前0.1.5候補の別1120件も保存しており、最終候補の1120件に混ぜない。
未採用の全サイズ共有候補は5手法測定前に置き換え、計画1120件をnot-run-supersededとして別記した。
旧時間を新規対応付き測定として扱わない。
