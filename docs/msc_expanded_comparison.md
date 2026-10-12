# MSC・DTL・DTLX・GeneRax の新規拡大比較

2026-10-12。前回の小規模比較に続き、各条件の独立系譜を2個から10個へ増やした。
凍結した実装で、新しい120独立系譜・480入力・6方式の計2,880実行を完了した。
この評価は D/T/L のない MSC 生成条件に限定する。MSC方式だけが真の coalescent
枝長を使うため、一般的な優劣や未知の人口動態での性能とは区別する。

8種・100サイトではMSC sumと配列のみの差が−0.1000、pooled 95% CIは
[−0.1633, −0.0383]。500サイトでも差は−0.0550 [−0.1017, −0.0150]だった。
4種では配列のみへの改善を再現しなかった。8種・500サイトのDTLXとの差はCIがゼロを含み、
すべての比較相手への優位は確定していない。max/sumの差も小さく、根の扱いの勝者は確定しない。

## 条件と公平性

- 4/8種、balanced/ladder、内部枝0.05/0.5/2 coalescent units、各セル10系譜。
- 各サイズ60独立系譜。100/500サイト、NJ/random の2初期樹。実現した不一致による選別なし。
- JC 配列モデル。population size=1、ploidy=1、recombination=0、真の系譜を0.1倍。
- 6方式に同じ配列・mapping・初期樹・種樹を与え、1スレッド・外部時間上限15秒で直列実行。
- MSCの枝長調整・候補選別、aioiの既存ML探索は変更せず、SPR半径5。
- aioi/MSCは20万評価・100ラウンド。GeneRaxには同じ評価数上限を指定する機能がない。
- DTL/DTLX/GeneRaxは種樹のトポロジーを使う。MSCだけが既知の coalescent 枝長を使う。
- GeneRax 2.1.3 の同一commitをC/C++とも -O3、assertion有効、MPI/OpenMPなしで再ビルド。
- 配列のみは根を推定しない。MSC sumの出力根は条件付き最大確率の根であり、目的関数は根の確率和。

GeneRaxの固定種樹・DTLモデルは[公式説明](https://github.com/BenoitMorel/GeneRax/blob/56f3ed0fb55a6e57397d2816348b70e4c31a3890/README.md)、
MSCの時間尺度は[msprime公式説明](https://tskit.dev/msprime/docs/stable/ancestry.html#sec-ancestry-ploidy)で確認した。
GeneRaxは比較専用の独立プロセスであり、aioi製品へコードをリンク・同梱していない。

## 精度

正規化した非根付き RF（小さいほど良い）。各行は60系譜×2初期樹。

| 条件 | 配列のみ | MSC max | MSC sum | aioi DTL | aioi DTLX | GeneRax DTL |
|---|---:|---:|---:|---:|---:|---:|
| 4-species:n100 | 0.1250 | 0.1333 | 0.1333 | 0.2167 | 0.2000 | 0.2500 |
| 4-species:n500 | 0.0667 | 0.0667 | 0.0667 | 0.1333 | 0.0833 | 0.1833 |
| 8-species:n100 | 0.2817 | 0.1850 | 0.1817 | 0.2433 | 0.2517 | 0.2550 |
| 8-species:n500 | 0.1517 | 0.0933 | 0.0967 | 0.1333 | 0.1200 | 0.1333 |

![平均樹形誤差](figures/msc-expanded-rf.png)

## 系譜単位の差と不確実性

初期樹を系譜内で平均し、サイト長ごとに60独立系譜を1万回 paired bootstrap した。
初期樹やサイト長を独立標本として数えていない。層別CIは形状・内部枝の構成を固定し、
pooled CIは条件混合も変動させる。双方を生成前に規定した。各比較のCIは多重比較補正なしで、
平均値だけを根拠にすべての条件での優位を結論しない。負の差はMSC sumのRFが小さいことを示す。

| 条件 | 比較相手 | sum−相手 | 層別95% CI | pooled 95% CI | 勝/同等/敗（系譜） |
|---|---|---:|---|---|---|
| 4-species:n100 | Sequence | 0.0083 | [-0.0417, 0.0583] | [-0.0417, 0.0583] | 1/57/2 |
| 4-species:n100 | aioi DTL | -0.0833 | [-0.1667, -0.0167] | [-0.1667, 0.0000] | 6/53/1 |
| 4-species:n100 | aioi DTLX | -0.0667 | [-0.1500, 0.0000] | [-0.1500, 0.0000] | 5/54/1 |
| 4-species:n100 | GeneRax DTL | -0.1167 | [-0.2000, -0.0417] | [-0.2083, -0.0333] | 13/45/2 |
| 4-species:n500 | Sequence | 0.0000 | [-0.0500, 0.0500] | [-0.0500, 0.0500] | 1/58/1 |
| 4-species:n500 | aioi DTL | -0.0667 | [-0.1500, 0.0000] | [-0.1500, 0.0167] | 5/54/1 |
| 4-species:n500 | aioi DTLX | -0.0167 | [-0.0667, 0.0333] | [-0.0833, 0.0333] | 2/57/1 |
| 4-species:n500 | GeneRax DTL | -0.1167 | [-0.2000, -0.0417] | [-0.2000, -0.0333] | 12/47/1 |
| 8-species:n100 | Sequence | -0.1000 | [-0.1400, -0.0583] | [-0.1633, -0.0383] | 28/20/12 |
| 8-species:n100 | aioi DTL | -0.0617 | [-0.0950, -0.0283] | [-0.0967, -0.0267] | 19/36/5 |
| 8-species:n100 | aioi DTLX | -0.0700 | [-0.1033, -0.0383] | [-0.1050, -0.0367] | 19/38/3 |
| 8-species:n100 | GeneRax DTL | -0.0733 | [-0.1050, -0.0417] | [-0.1083, -0.0400] | 24/31/5 |
| 8-species:n500 | Sequence | -0.0550 | [-0.0900, -0.0200] | [-0.1017, -0.0150] | 15/40/5 |
| 8-species:n500 | aioi DTL | -0.0367 | [-0.0667, -0.0067] | [-0.0683, -0.0050] | 14/42/4 |
| 8-species:n500 | aioi DTLX | -0.0233 | [-0.0483, 0.0000] | [-0.0500, 0.0017] | 10/47/3 |
| 8-species:n500 | GeneRax DTL | -0.0367 | [-0.0650, -0.0100] | [-0.0650, -0.0083] | 16/40/4 |

![対応する系譜での差](figures/msc-expanded-pairs.png)

## 根の精度

真の遺伝子樹の根分割に一致した数（各120実行）。配列のみの根は任意なので除外した。
非根付き樹形の改善は、真の根を一様に復元できることを意味しない。

| 条件 | MSC max | MSC sum | aioi DTL | aioi DTLX | GeneRax DTL |
|---|---:|---:|---:|---:|---:|
| 4-species:n100 | 60/120 | 60/120 | 48/120 | 62/120 | 45/120 |
| 4-species:n500 | 60/120 | 60/120 | 52/120 | 62/120 | 48/120 |
| 8-species:n100 | 44/120 | 44/120 | 42/120 | 43/120 | 40/120 |
| 8-species:n500 | 46/120 | 46/120 | 38/120 | 48/120 | 36/120 |

## 実行状態・探索依存

全体の実行状態: `{'success': 2863, 'partial': 17}`。
partial は評価上限内の best-so-far を保持した実行。success も局所探索であり大域最適性を意味しない。
時間上限・失敗・欠測は削除せず保存する。比較値は両方式で2初期樹がそろう系譜に対応させる。

| 条件 | 方式 | success/partial/timeout/failed | 平均秒 | 最大RSS MB | 初期樹で異なる非根付き樹形/60 |
|---|---|---|---:|---:|---:|
| 4-species:n100 | Sequence | 120/0/0/0 | 0.013 | 2.98 | 1 |
| 4-species:n100 | MSC max | 120/0/0/0 | 0.013 | 3.03 | 0 |
| 4-species:n100 | MSC sum | 120/0/0/0 | 0.013 | 3.05 | 0 |
| 4-species:n100 | aioi DTL | 120/0/0/0 | 0.031 | 3.64 | 0 |
| 4-species:n100 | aioi DTLX | 120/0/0/0 | 0.073 | 3.87 | 0 |
| 4-species:n100 | GeneRax DTL | 120/0/0/0 | 0.081 | 11.45 | 10 |
| 4-species:n500 | Sequence | 120/0/0/0 | 0.015 | 3.06 | 0 |
| 4-species:n500 | MSC max | 120/0/0/0 | 0.015 | 3.15 | 0 |
| 4-species:n500 | MSC sum | 120/0/0/0 | 0.015 | 3.15 | 0 |
| 4-species:n500 | aioi DTL | 120/0/0/0 | 0.042 | 3.78 | 0 |
| 4-species:n500 | aioi DTLX | 120/0/0/0 | 0.087 | 3.95 | 0 |
| 4-species:n500 | GeneRax DTL | 120/0/0/0 | 0.081 | 11.44 | 8 |
| 8-species:n100 | Sequence | 120/0/0/0 | 0.102 | 3.87 | 24 |
| 8-species:n100 | MSC max | 118/2/0/0 | 0.221 | 4.46 | 10 |
| 8-species:n100 | MSC sum | 118/2/0/0 | 0.221 | 4.51 | 7 |
| 8-species:n100 | aioi DTL | 115/5/0/0 | 0.219 | 5.78 | 0 |
| 8-species:n100 | aioi DTLX | 114/6/0/0 | 0.442 | 5.96 | 1 |
| 8-species:n100 | GeneRax DTL | 120/0/0/0 | 0.134 | 11.86 | 10 |
| 8-species:n500 | Sequence | 120/0/0/0 | 0.266 | 4.54 | 11 |
| 8-species:n500 | MSC max | 120/0/0/0 | 0.373 | 5.18 | 5 |
| 8-species:n500 | MSC sum | 120/0/0/0 | 0.372 | 5.18 | 5 |
| 8-species:n500 | aioi DTL | 120/0/0/0 | 0.438 | 6.68 | 1 |
| 8-species:n500 | aioi DTLX | 118/2/0/0 | 0.880 | 7.11 | 0 |
| 8-species:n500 | GeneRax DTL | 120/0/0/0 | 0.191 | 12.17 | 5 |

時間はプロセス起動・出力・最終診断を含む、このmacOS arm64ワークステーションでの観測値。
実装・探索・境界条件の違いがあるため、同じ評価数や目的関数値を方式間で同一視しない。

上限に達した17件を除く感度分析も保存した。8種の平均的な改善方向は保たれたが、
難しい例を除外する選択になるため、全件を含めた主解析と区別する。
[完了実行のみの感度分析](validation/msc-expanded-completed-sensitivity.json)

## 正の転移パラメータ

真の T=0 でも、DTLモデルがILS由来の不一致を正の転移propensityで吸収する場合がある。
以下は「転移イベント検出率」ではなく、fitted dimensionless propensity の正値頻度である。
閾値1e-6/0.001/0.01を事前規定し、境界近傍への依存を保存した。

| 条件 | 方式 | T>1e-6 | T>0.001 | T>0.01 | 平均T |
|---|---|---:|---:|---:|---:|
| 4-species:n100 | aioi DTL | 0.150 | 0.150 | 0.150 | 0.0537 |
| 4-species:n100 | aioi DTLX | 0.083 | 0.083 | 0.083 | 0.0403 |
| 4-species:n100 | GeneRax DTL | 0.200 | 0.200 | 0.200 | 0.0631 |
| 4-species:n500 | aioi DTL | 0.217 | 0.217 | 0.217 | 0.0717 |
| 4-species:n500 | aioi DTLX | 0.100 | 0.100 | 0.100 | 0.0484 |
| 4-species:n500 | GeneRax DTL | 0.250 | 0.250 | 0.250 | 0.0784 |
| 8-species:n100 | aioi DTL | 0.500 | 0.500 | 0.500 | 0.1384 |
| 8-species:n100 | aioi DTLX | 0.425 | 0.425 | 0.425 | 0.1081 |
| 8-species:n100 | GeneRax DTL | 0.492 | 0.492 | 0.492 | 0.1005 |
| 8-species:n500 | aioi DTL | 0.633 | 0.633 | 0.633 | 0.1888 |
| 8-species:n500 | aioi DTLX | 0.500 | 0.500 | 0.500 | 0.1421 |
| 8-species:n500 | GeneRax DTL | 0.633 | 0.633 | 0.633 | 0.1405 |

## 探索とモデルの好みの診断

960件のaioi DTL/DTLX fitそれぞれに、配列のみ・MSC sum・GeneRaxが返した樹を与え、
元の最終固定パラメータで計2,880候補を評価した。パラメータ・根・枝長は再最適化しない。
元のスコアより高い候補は5件の入力/モデル組に見つかった（success後3件、partial後2件）。
いずれも非根付きRFは同じであり、検出したスコアの見逃しから樹形誤差の改善は確認できなかった。
最大スコア差は約0.783。元のratesで確率ゼロになる候補もあり、候補の再推定なしに
モデルの好みと探索不足を完全に切り分けたとは言えない。この検査は見逃しの下限診断である。
[全診断記録](validation/msc-expanded-search-audit.json)

## 独立検証と保存先

- 入力・ソース・実行ファイルの凍結hash確認。実行件数 **2880**。
- DendroPyによる独立 rooted/unrooted RF照合 **5760** 件。
- aioiの最終固定パラメータで再評価 **960** 件。最大差 `9.09e-13`。
- GeneRax樹のJC配列尤度をaioiで独立計算 **480** 件。丸め後statsとの最大差 `0.00491`。
- 真の系譜のMSC確率をdense CTMCで独立計算 **120** 件。最大log差 `4.32e-13`。
- 目的関数、探索履歴の単調性、評価数、根重み正規化、最終状態を確認。

[protocol](validation/msc-expanded-protocol.json)、[集計](validation/msc-expanded-summary.json)、
[独立検証](validation/msc-expanded-verification.json)、[比較依存物](validation/generax-expanded-dependency.json)。
全入力・コマンド・出力・ログ・manifest は `benchmarks/results/msc-comparison-expanded/` に保持。

## 再現と範囲

```sh
python benchmarks/generax/msc_comparison_expanded.py setup
python benchmarks/generax/msc_comparison_expanded.py run
python benchmarks/generax/msc_comparison_expanded.py analyze
python benchmarks/generax/msc_comparison_expanded.py verify
python benchmarks/generax/msc_expanded_search_audit.py
python benchmarks/generax/msc_expanded_report.py
```

Python 3.12、msprime 1.4.4、NumPy 2.5.4、SciPy 1.18.1、DendroPy 5.0.8、jsonschema、
Matplotlibを開発環境に使う。通常のC++製品ビルドはこれらを要求しない。
`setup` は既存実験を拒否し、`run` は完了記録を読み戻す。新規評価は `--directory` に
新しい保存先を指定する。既存の入力・protocol・hashを書き換えて再利用しない。

この評価には D/T/L を含む生成条件、多コピー、未知の人口動態、gene timesと配列の
joint integration、32/50種のMSC探索を含めない。一般DTL+MSCの実装・製品採用には
これらの条件と、局所探索・モデルの好みを切り分ける追加検証が必要である。

次の優先課題は、同じ候補樹の根・枝長・DTL/ηを再推定した診断と、coalescent枝長を
未知にしたMSCの感度評価である。今回の8種での改善は単一コピーMSC研究を続ける根拠になるが、
既知の真値に依存したまま多コピーDL+MSCや製品統合へ進む根拠にはしない。
