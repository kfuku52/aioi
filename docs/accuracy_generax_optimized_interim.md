# aioi 最適化後の比較

68 independent histories, 140 inputs, 618 serial commands.

各条件を独立に評価する。精度は反復数を増やしても独立標本を増やさず、family単位で対応付きbootstrapを行う。区間は探索的95%区間で多重比較補正はしない。時間比は両者が完走した入力の幾何平均。打切りや部分結果を成功として混ぜない。

| 条件 | 完走 aioi / 旧版 / GeneRax | RF aioi / 旧版 / GeneRax | 時間比 aioi / 旧版 | 時間比 aioi / GeneRax |
|---|---|---|---|---|
| event-rates:high-duplication:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0312 / 0.0312 / 0.0312 | 0.9439 | 0.6907 |
| event-rates:high-loss:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0000 / 0.0000 / 0.0000 | 0.8129 | 0.5353 |
| event-rates:high-transfer:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0357 / 0.0357 / 0.0614 | 0.6652 | 0.5331 |
| event-rates:high-turnover:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0526 / 0.0526 / 0.0526 | 0.6736 | 0.5857 |
| event-rates:low-loss:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.0000 / 0.0000 / 0.0000 | 0.8110 | 0.5110 |
| event-rates:low-transfer:0.3:250:NJ | 4/4 / 4/4 / 4/4 | 0.1000 / 0.1000 / 0.0500 | 1.0898 | 0.6137 |
| information:0.05:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0000 / 0.0000 / 0.0000 | 1.0432 | 0.5126 |
| information:0.05:250:NJ | 8/8 / 8/8 / 8/8 | 0.0651 / 0.0651 / 0.0651 | 0.8248 | 0.7060 |
| information:0.05:50:NJ | 8/8 / 8/8 / 8/8 | 0.1577 / 0.1399 / 0.1860 | 0.9066 | 1.1102 |
| information:0.3:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0000 / 0.0000 / 0.0000 | 1.1101 | 0.4992 |
| information:0.3:250:NJ | 8/8 / 8/8 / 8/8 | 0.0139 / 0.0139 / 0.0139 | 0.9637 | 0.5226 |
| information:0.3:250:random | 8/8 / 8/8 / 8/8 | 0.0139 / 0.0139 / 0.0139 | 0.7766 | 0.8974 |
| information:0.3:50:NJ | 8/8 / 8/8 / 8/8 | 0.0677 / 0.0677 / 0.0816 | 0.8417 | 0.8759 |
| information:1.2:2000:NJ | 8/8 / 8/8 / 8/8 | 0.0000 / 0.0000 / 0.0139 | 0.9757 | 0.7827 |
| information:1.2:250:NJ | 8/8 / 8/8 / 8/8 | 0.0930 / 0.0930 / 0.0970 | 0.6710 | 0.8138 |
| information:1.2:50:NJ | 8/8 / 8/8 / 8/8 | 0.1873 / 0.1672 / 0.2376 | 0.9156 | 1.5408 |
| sampling:missing-detection:0.3:250:NJ | 6/6 / 6/6 / 6/6 | 0.0278 / 0.0278 / 0.0615 | 0.8574 | 0.6298 |
| size:16 | 4/4 / 4/4 / 4/4 | 0.0455 / 0.0455 / 0.0455 | 0.6614 | 0.6041 |
| size:32 | 4/4 / 4/4 / 4/4 | 0.0000 / 0.0000 / 0.0000 | 0.1801 | 0.8106 |
| size:50 | 0/4 / 0/4 / 4/4 | — / — / — | — | — |
| substitution:GTR | 6/6 / 6/6 / 6/6 | 0.0000 / 0.0000 / 0.0185 | 0.3165 | 0.4978 |
| substitution:GTR+G4 | 6/6 / 6/6 / 6/6 | 0.0333 / 0.0333 / 0.0333 | 0.4125 | 1.1309 |
| substitution:JC+G4 | 6/6 / 6/6 / 6/6 | 0.0000 / 0.0000 / 0.0098 | 0.6010 | 0.8116 |

RFの3列は、旧版との完走対応組とGeneRaxとの完走対応組が異なる場合がある。組別の母数・平均・区間はsummary.jsonを参照する。

![Comparison](../benchmarks/results/generax-optimized-heldout/comparison.png)

旧版は同じ入力と同じ時間・評価回数・SPR半径で再実行した。GeneRaxは独立した公式Debugビルド（-O3、assert有効）、CPU1worker。モデルの率の意味、転送先、探索アルゴリズム・停止基準は一致しないため、双方の生joint scoreを精度順位として使わない。

Statuses: {'success': 610, 'timeout': 4, 'partial': 4}. Higher GeneRax candidates under aioi's fixed final parameters: 0.

Raw results, run arguments, timings, parameter estimates, independent verification and provenance are retained in benchmarks/results/generax-optimized-heldout/.
