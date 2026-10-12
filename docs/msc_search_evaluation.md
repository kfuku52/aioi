# 単一コピー MSC 樹探索の継続評価

2026-10-12。中断していた実験を `/opt/benchmark/user/repos/aioi` で完了した。
既知の coalescent 枝長を使う MSC topology prior は、この小規模標本では
8種の平均樹形誤差を下げた。根の最大確率と確率和は全96入力で同じ
非根付き樹形を返した。ただし条件混合の変動も含める感度分析では区間が
ゼロを含み、一般的な精度優位や製品への採用は確定できない。

## 実装・条件

`AIOI_BUILD_BENCHMARKS=ON` で `aioi_msc_reference` と `aioi_msc_search`
を構築できるようにした。通常ビルドとインストールには含めない。
同じ MSC 実装、枝長調整、半径5の SPR、候補選別を使い、目的関数を比較した。

- `sequence`: JC 配列尤度のみ。根は推定せず、根の精度集計から除外する。
- `max`: 配列尤度 + `log max_root P_MSC(rooted G | S)`。
- `sum`: 配列尤度 + `log sum_root P_MSC(rooted G | S)`。

MSC の両方式は条件付き最大確率の根を出力する。`sum` の目的関数は
根の確率和を使い、出力する根の選択と区別する。評価数・時間上限、部分結果、
目的関数の履歴、根の条件付き重みを記録し、既存出力への上書きは拒否する。

4種・8種、balanced/ladder、内部枝0.05/0.5/2 coalescent units、各セル2系譜。
計24独立系譜（各サイズ12）、100/500サイト、NJ/random 初期樹で
96入力×3方式＝288実行。各実行の上限は20万評価・10秒・100ラウンド・1スレッド。
順番は入力ごとに回し、直列実行した。実装・条件・seed は生成前に凍結した。
実現した不一致の有無では系譜を選別していない。

msprime 1.4.4、population size=1、ploidy=1、recombination=0 で1種1コピーを
生成した。真の系譜の枝長を0.1倍し、独立した解析的 JC 遷移で配列を生成。
ploidy を明示して時間尺度を合わせた。
[msprime の時間尺度](https://tskit.dev/msprime/docs/stable/ancestry.html#sec-ancestry-ploidy)

## 精度と不確実性

正規化した非根付き RF（小さいほど良い）。各行は12系譜×2初期樹。

| 条件 | 配列のみ | MSC max | MSC sum | sum−配列 | 層別95% CI（事前規定） | pooled 系譜95% CI（感度分析） |
|---|---:|---:|---:|---:|---|---|
| 4種・100サイト | 0.2083 | 0.0833 | 0.0833 | −0.1250 | [−0.2917, 0.0417] | [−0.3750, 0.0833] |
| 4種・500サイト | 0.0000 | 0.0000 | 0.0000 | 0.0000 | [0.0000, 0.0000] | [0.0000, 0.0000] |
| 8種・100サイト | 0.2833 | 0.1333 | 0.1333 | −0.1500 | [−0.2333, −0.0667] | [−0.4083, 0.0750] |
| 8種・500サイト | 0.1000 | 0.0167 | 0.0167 | −0.0833 | [−0.1000, −0.0667] | [−0.2000, 0.0000] |

初期樹を系譜内で平均し、系譜を独立単位として1万回 bootstrap した。
サイト長・初期樹を独立標本として数えていない。層別区間は形状・内部枝の
セルを固定するが、各セル2系譜しかない。改善が同じセルの2系譜に集中すると
区間は狭くなりやすい。事後の pooled 感度分析は条件混合も再標本化する。
双方を保存し、狭い区間だけを根拠に優位と結論しない。

8種・100サイトの MSC sum は系譜内平均で5勝・3同等・4敗。
500サイトは2勝・10同等で、改善が2系譜に集中した。MSC の根が正しかった
実行数は、4種で各サイト長8/24、8種で14/24。最大確率の根にも不確実性は残る。
条件付き根重みはモデル内の重みであり、bootstrap support や人口動態を
積分した posterior ではない。

## 時間・探索限界

| 条件 | 配列のみ平均秒 | MSC max 平均秒 | MSC sum 平均秒 |
|---|---:|---:|---:|
| 4種・100サイト | 0.0148 | 0.0139 | 0.0146 |
| 4種・500サイト | 0.0176 | 0.0168 | 0.0171 |
| 8種・100サイト | 0.1222 | 0.2192 | 0.2184 |
| 8種・500サイト | 0.2501 | 0.3670 | 0.3600 |

最大 RSS は約5.1 MB。macOS arm64 のこのワークステーションでの値で、
起動・最終根診断を含む。初期の4種実行には独立数学検証との短い重複があり、
ミリ秒差から速度優位を主張しない。288件すべて終了コード0、部分結果なし。
局所探索の大域最適性は保証されない。8種の配列のみは100サイトで12系譜中
3系譜、500サイトで1系譜の NJ/random 樹形が異なった。MSC は同じ樹形だったが
枝長目的関数の差は残った。budget 内完了と大域最適化完了を区別する。

## 検証と記録

- Release CTest **8/8**。解析的3種 root sum/max、配列対照、budget=1 の部分結果、
  出力保護、単一コピー制約を含む。
- ASan/UBSan CTest **8/8**。MSC probability/search の両方を構築した。
- 3種解析解、4〜5種の確率和、独立 dense CTMC 行列指数、2万回の独立 sampling を照合。
- 新規24系譜を4種・8種とも dense CTMC と照合。最大 log probability 差 **1.95×10⁻¹⁴**。
- 全288件の frozen source/binary/input hashes、目的関数、単調な履歴、根重み、評価上限を確認。
  探索プログラム自身も最終の uncached prior と配列の完全再評価を照合する。

検証用 TSV writer は末尾改行付き Newick から空行を作っていたため、文字列を
strip する修正を加えた。凍結済み探索と入力は変更していない。

[protocol](validation/msc-search-study-protocol.json)、
[集計](validation/msc-search-study-summary.json)、
[感度分析](validation/msc-search-study-sensitivity.json)、
[全件検証](validation/msc-search-study-verification.json)、
[数学検証](validation/msc-reference-handoff.json)、
[Release tests](validation/msc-search-ctest.log)、
[sanitizer tests](validation/msc-search-sanitize-ctest.log)。
入力・全コマンド・出力・RSS・manifest はローカルの
`benchmarks/results/msc-search-study/`、小さい記録は Git に保存した。

## 再現・次の段階

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --parallel 4
ctest --test-dir build --output-on-failure
# Python 3.12 / msprime 1.4.4 / NumPy 2.5.4 / SciPy 1.18.1 が必要。
# このmacOS driverは /usr/bin/time -l と dylib のhashを使う。
python benchmarks/generax/msc_search_study.py setup
python benchmarks/generax/msc_search_study.py run
python benchmarks/generax/msc_search_study.py analyze
python benchmarks/generax/msc_search_study.py verify
python benchmarks/generax/msc_search_audit.py
```

保存済み実験は `setup` が保護する。途中再開は `run` で完了結果を読み戻す。
未完了フォルダは点検を要求する。別実装・seed の評価には別の study directory
と protocol を使い、既存の checksum を書き換えない。

次は独立系譜数を増やし、DTL/DTLX/GeneRax を同じ新規入力で比較する。
既知 coalescent 枝長という追加情報を明示し、未知の人口動態の性能とは分ける。
今回のMSCは topology prior であり、gene times と配列の joint integration、
多コピー、D/T/L、一般的な DTL+MSC、32/50種への拡大は未実装である。
