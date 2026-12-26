# 自然界で起きた水平遺伝子転移の評価設計（2026-11-11）

> 配布版のアーカイブでは、実データを使った家族別の入力を除いています。[原資料の入手先と照合方法](data_provenance.md)を参照してください。

対象はイネ科 *Alloteropsis* と寄生植物 *Cuscuta* の自然界で起きた核ゲノムHGT。Förster et al. の *Bacillus* は実験的形質転換のため、自然HGTの正例・負例・集計から外す。過去の結果は実験データとして保存する。[Förster et al.](https://pubmed.ncbi.nlm.nih.gov/37971327/)

## 採点と比較条件

- 公開論文の候補ID、受容座位、供与系統の解像度、根拠、連鎖ブロックを方法の出力を見る前に登録する。主評価の正例には、転移候補を得た遺伝子樹に加え、受容ゲノムでの統合と供与系統を支持するゲノム上の証拠を要求する。例えば、供与系統に対応するイントロンや非コード隣接領域と受容側のゲノム文脈を照合する。遺伝子樹・reconciliationに依存するラベルは文献との一致率に使う。供与端または受容端の対応を解決できないラベルは採点不能と記録する。
- 主要指標は、供与側から受容側への向きを含む正例再現率。種樹上で両端が枝まで解決した集合と、少なくとも一方がクレードまでの集合を別々に集計する。正方向、逆方向のみ、その他の予測、転移なし、結果欠損を記録する。候補遺伝子数、推論家族数、採点可能家族数、連鎖ブロック数を明記し、区間推定は連鎖ブロック単位で再標本化する。
- 垂直継承を支持する独立のシンテニー証拠があり、該当系統に十分な観測がある座位を、種・配列数・アラインメント長を揃えた対照として選ぶ。偽陽性率と適合率・F1は、正負ラベルを事前に定義できた範囲で計算する。未注釈の予測は未判定として件数を報告する。対照の比率を固定し、適合率・F1はその評価集合の値として報告する。
- 各家族のアラインメント、遺伝子と種の対応、独立資料による根付き種樹、配列尤度で得た共通初期遺伝子樹を固定する。公開HGT判定に使われた遺伝子樹は初期樹に流用しない。固定樹のreconciliationと通常探索を別々に比較する。GeneRax DL/DTLとaioi DL/DLX/DTL/DTLXを同一家族で比較し、両系統群は別々に集計する。各条件で共通の置換モデルと1 CPU・6 GiB・180秒の上限を使う。aioiの尤度総評価上限は50万とし、共通のwall上限と実消費時間・評価回数を区別する。
- Tを持たないDL/DLXでは、正常に終了した入力のT予測を0として扱う。Tの適合率は予測0件なら未定義。予定した全実行について成功・partial・failed・timeout・missingを残し、再現率は全対象での回収率と完了条件付きの値を併記する。wallは線形軸で、成功数とあわせて示す。

## 入力の確認状況

| コホート | 公開資料 | 今回の確認 |
| --- | --- | --- |
| *Alloteropsis* | [Raimondeau et al.](https://nph.onlinelibrary.wiley.com/doi/10.1111/nph.19272) · [Dryad](https://doi.org/10.5061/dryad.sbcc2fr9s) | 提供された `Alignments.zip` の179 PHYLIPアラインメントと補足表を確認。Table S6の最終168候補のうち166候補を168アラインメント・82ブロックに照合。 |
| *Cuscuta campestris* | [Vogel et al.](https://www.nature.com/articles/s41467-018-04344-z) · [OSF](https://osf.io/KQD9V/) | 公開タンパク質アラインメント72ファイル、1,980行、固有の受容遺伝子ID 72件。全72件が補足Table 4の73候補に一致し、`Cc046970` のアラインメントが見つからなかった。Fig. 5aは36転移イベントを図示する。 |

`Alignments.zip` のサイズとSHA-256はDryadの公開ファイル目録と一致。両ファイルのZIP CRCを検査し、全179アラインメントの行数・列数・名前の一意性・DNA文字を検証した。最終候補の照合にはTable S6の代表遺伝子IDを使い、Table S4/S8の短鎖リード検査・初期候補ID・領域を別の列に残した。最終候補に対応する168アラインメントには、同一候補に属する非重複の2断片が2組含まれる。本文の82ブロックに対して補足表の全168候補には84種類のブロックIDがあり、`LGT-037a` と `LGT-042a` は対応するアラインメントを欠く。残る11アラインメントはTable S8にのみ対応する。補足表に記載された供与クレードは主に系統推定に基づく。Table S4の短鎖リード検査に合格した98アラインメントでも、供与方向を支持するゲノム証拠は別に確認する。[Dryadの公開ファイル目録](https://datadryad.org/api/v2/versions/281901/files) · [照合表](validation/natural-hgt-20261111/alloteropsis-alignment-inventory.tsv) · [集計と入力ハッシュ](validation/natural-hgt-20261111/alloteropsis-inventory.json)

入力ヘッダーには原著の `LGT` ラベルが含まれる。推論入力には中立な連番と種マップだけを渡し、原名と候補ラベルの対応表は採点側で保持する。草本の独立した核遺伝子種樹としてGPWG IIIのASTRAL-Pro樹と試料メタデータを取得した。アラインメントと種樹で学名や試料名が異なるため、供与端・受容端を含む同義名の照合と根の確定が必要。[GPWG III公開データ](https://zenodo.org/records/13778480)

### ゲノム上の証拠を照合した方向ラベル候補

| コホート | ブロック | 方向 | 公開アラインメントとの照合 |
| --- | --- | --- | --- |
| *Alloteropsis* | AUS1 fragment A | *Themeda triandra* に近い系統 → *A. semialata* | `ASEM_AUS1_12633` と `ASEM_AUS1_12635` がTable S8の同一ブロックに属し、両方のアラインメントに *Themeda* が含まれる。2019年のFig. 6は長い非コード領域も供与側に対応することを示す。両遺伝子はTable S6の最終代表配列とは別枠で扱う。 |
| *Alloteropsis* | AUS1 fragment C | Andropogoneaeの *Iseilema* に近い系統 → *A. semialata* | `ASEM_AUS1_20547` と `ASEM_AUS1_20548` をTable S8の同一ブロックに照合し、両アラインメントに *I. membranaceum* が含まれることを確認。Fig. 6のマッピングは *Iseilema* に近い供与系統を支持する。 |

[Dunning et al., Fig. 6](https://eprints.whiterose.ac.uk/id/eprint/142929/1/4416.full.pdf) · [照合表の `scan_fragment` 列](validation/natural-hgt-20261111/alloteropsis-alignment-inventory.tsv)

*Cuscuta* の入力はOSF記載のSHA-256と一致した（`c553dff1aef2a40489affd1495f3ead2fcc65268bb01915949c467f91e918eb8`）。全72ファイルで同一アラインメント内の行長は一致し、全ギャップ行は0。16ファイルに同一ヘッダーの繰り返しがあり、同一ヘッダーの配列はファイル内で一致した。終止記号を持つ1,733行はすべて非ギャップ配列の末端にのみ記号があった。種マップと照合して同じ配列の重複行を除き、終止記号はギャップへ統一する。

Fig. 5cの *Daucus* に近い系統から *C. campestris* への転移候補について、公開アラインメント内に `Cc021598_t1`、`Cc021599_t1`、`Cc021601_t1` とそれぞれの `Dcarota` 行を確認した。論文が示す同じゲノム領域に属し、後二者は受容側の重複候補なので、3アラインメントを1つの連鎖ブロックとして扱う。現生の *D. carota* を歴史的な供与種に固定せず、確認できる供与系統の解像度で採点する。[Vogel et al., Fig. 5](https://www.nature.com/articles/s41467-018-04344-z/figures/5)

*Cuscuta* の候補とは別に抽出した遺伝子で推定した種樹を、論文の補足Fig. 5で確認した。機械可読な樹を用意して、アラインメントの種名と照合する。[Vogel et al., 補足資料](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41467-018-04344-z/MediaObjects/41467_2018_4344_MOESM1_ESM.pdf)

## 方向を採点する先行比較の登録（2026-11-11）

正例は、同じブロックを重複計上しないよう *Alloteropsis* のAUS1 fragment A/B/Cから各1家族（`12633`、`07324`、`20548`）、*Cuscuta* からニンジン近縁ブロックとCYP81Qを各1家族採る。Fragment Bは供与側と対応する転移因子の分布と受容ゲノムへの組み込みが方向の根拠。CYP81Qは祖先のLamiales系統から *Cuscuta* への移動を採点する。受容側のSolanalesシンテニー内にCYP81Qが入り、Lamiales側では別の保存された文脈にある。CYP81Qの採点は、*C. campestris* と *C. australis* の両方を含む祖先枝を求める。[Dunning et al.](https://pubmed.ncbi.nlm.nih.gov/30787193/) · [Ono et al., Fig. 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC13591195/)

- 主指標は、予測された供与枝の全末端が登録した供与クレード内にあり、受容枝の末端集合が登録値と一致し、移動した遺伝子の子孫に証拠座位が含まれる正例の割合。CYP81Qでは両受容種の座位を要求する。逆方向のみの結果、その他の転移、無転移、判定不能を別記する。再現率の分母は予定した全正例。垂直継承対照の偽陽性率は、完全な履歴が得られた対照家族のうちTを一つ以上予測した割合とし、欠損のある場合は全対照を分母にした最良・最悪範囲も示す。
- 草本の対照はGPWG IIIのAngiosperms353マーカーを使う。3参照ゲノムの固有座標へ整列し、AUS1と *Setaria italica*、AUS1と *Sorghum bicolor* のそれぞれで同じ染色体上の両側に共線なマーカーがあることを要求する。*Cuscuta* の対照は6種で一意な相互上位ヒットがあり、*Ipomoea nil* とトマトの両方で *C. campestris* 座位を挟む共線アンカーを要求する。対照は正例の長さに近いものから最大24家族ずつ選び、同一染色体上で草本は1 Mb、*Cuscuta* は30遺伝子以上離す。正例に複数コピーが残るため、単一代表コピーの対照とはコピー数や種の構成に差がある。偽陽性率の適用先はこの対照群とする。
- 種樹はGPWG IIIの核遺伝子樹、*Cuscuta* はKewのAngiosperms353核遺伝子樹を対応する種へ枝刈りする。Kew樹で *I. nil* は同属の *I. triloba*、外群の *A. hypochondriacus* は同属の *A. tricolor* を枝の代理とする。供与端は採点対象の木に含まれるクレードの代表までの解像度とする。DNAはGTR+G4、アミノ酸はLG+G4。IQ-TREEの配列のみの推定樹を中点で根付け、固定樹と通常探索の共通初期樹として使う。固定樹では出力の根付きトポロジーを照合する。[GPWG III](https://zenodo.org/records/13778480) · [Kewの樹](https://zenodo.org/records/10778207)
- 6法は家族内で実行順を固定seedでシャッフルする。ローカルの同一ホストで逐次実行し、1 CPU threadと180秒のwall上限、6 GiBのRSS監視を共通にする。aioiは総評価回数50万で検査する。探索アルゴリズムと実際の消費時間は各手法のものを使う。正例が少ないため探索的な先行比較として扱い、各率には件数を付記する。

固定樹条件で共通にするのは根付きトポロジーと開始枝長。GeneRaxの `EVAL` は枝長と率を再最適化し、aioiの `evaluate` は枝長を保持して率を推定する。両者ともundatedモデルを使用する。推論出力が持つ代表reconciliationを採点し、別のパーサで遺伝子樹から転移を再推定しない。

### 入力・座位の検査

- 草本の6種Angiosperms353アラインメントは177件。固有のゲノム位置へ対応したマーカーはAUS1で176件、*Setaria italica* と *Sorghum bicolor* で各177件。両方の種との共線条件を通過した76件から対照24家族を選んだ。[GPWG III](https://zenodo.org/records/13778480)
- 草本の種樹と対照のマーカーには由来の重なりがある。対照24マーカーと同じAngiosperms353遺伝子の別パラログを除いた公開遺伝子樹で種樹を照合し、対照の6種から作る全15 quartetで登録種樹の分割が最多だった。*Cuscuta* の対照は公開Cerda orthogroupの24異なるグループに対応する。[草本種樹の独立マーカー検査](validation/natural-hgt-20261111/grass-reference-audit.json)
- *Cuscuta* の相互上位ヒットと共線条件を通過した354件から対照24家族を選んだ。ニンジン近縁ブロックで使った `Dcarota` 配列はGenBank `KZN03944.1` の468アミノ酸と一致した。受容側の2配列は独立に組み立てたCerdaの第12染色体上で近接する座位 `g004860` と `g004880` に対応する。CYP81Qの受容側はCerdaの第7・第13染色体のコピーと *C. australis* の `RAL50776.1`、供与側はセサミの `BAE48234.1` を用いた。[Cerda-Herrera et al.](https://pubmed.ncbi.nlm.nih.gov/40831357/) · [Vogel et al.](https://www.nature.com/articles/s41467-018-04344-z) · [Ono et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13591195/)
- 正例5件は独立の転移ブロック各1件。対象正例と対照を含む53家族のアラインメント・種マップ・種樹・根付き初期樹とラベルを保存し、各入力を登録時のSHA-256と照合した。[配布版の入力目録](validation/natural-hgt-20261111/pilot-inputs.zip)を参照。[入力ハッシュと由来](validation/natural-hgt-20261111/pilot-input-provenance.json)

## 6手法の先行比較結果

*Alloteropsis* 27家族と *Cuscuta* 26家族を、aioi 0.1.30-devとGeneRax 2.1.3で比較した。Apple M2 Maxの同じホストで53家族 × 6手法 × 2条件をすべて新規に実行し、636/636件が成功した。partial・failed・timeout・missingは各0件。最長wallは15.43秒、最大RSSは37.0 MiB、aioiの最多総評価は257,482回。初回の草本試行は現行CLIに存在しない `--x-activation-penalty` のため中断し、修正後は全手法を同一条件で再実行した。旧試行の104失敗と13未実行は監査記録に保存した。[全実行の状態と計測](validation/natural-hgt-20261111/natural-hgt-run-status.tsv) · [実行監査](validation/natural-hgt-20261111/pilot-execution-audit.json)

### 通常探索の結果

遺伝子樹が未知の利用場面に合わせ、根・トポロジーを推定する通常探索を報告の中心に置く。

| コホート | GeneRax DTL 回収・偽陽性 | aioi DTL 回収・偽陽性 | aioi DTLX 回収・偽陽性 |
| --- | ---: | ---: | ---: |
| *Alloteropsis* | 3/3・1/24 | 3/3・1/24 | 3/3・0/24 |
| *Cuscuta* | 0/2・4/24 | 1/2・2/24 | 1/2・1/24 |

「回収」は方向付き正例、「偽陽性」はTが出た垂直継承対照家族。GeneRax DL、aioi DL、aioi DLXは設計上Tを予測せず、両指標の分子は0。aioi DTLXはaioi DTLと同じ正例を回収し、対応する対照家族で各群1件ずつ偽陽性が解消した。新たな偽陽性は0件。この先行比較で観測された差は48対照中2家族で、通常探索での一般的な優位性を評価するには正例・対照を増やした独立比較が必要。

翌日の固定状態の交差評価では、その2家族の無根樹はDTLとDTLXで同じだった。DTLの推定率を保ってDTLXの根とηを組み合わせると両方で転移が消え、DTLの根でηだけ変えた場合は両方で転移が残った。[交差評価424件](accuracy_sprint_20261112.md#11-自然hgt対照でdtlxの偽陽性が減った理由)

先行の対照と近傍座位を除いた追試では、*Cuscuta* 100家族の偽陽性がaioi DTLとGeneRax DTLの各16件に対しaioi DTLXで4件だった。aioiの対応差は12ポイント（95%区間1.47～21.23ポイント）。草本34家族ではGeneRax DTL 2件、aioi DTL 1件、aioi DTLX 0件だった。先行5正例と追試対照は別コホートである。[独立対照の設計・結果・図](accuracy_sprint_20261112.md#12-独立した植物の垂直継承対照)

追試で転移が消えた13家族では、DTLの推定率を保ち、DTLXの返却樹とηを組み合わせると全例で転移が消えた。無根樹が同じ9家族では根とηの変更で再現し、根だけ、ηだけを変えた場合は転移が残った。[独立対照の交差評価](accuracy_sprint_20261112.md#13-独立植物対照で根とxの効果を再確認)

*Cuscuta* のCYP81Qはaioi DTLとDTLXが回収した。ニンジン近縁ブロックはどの手法でも方向を回収できず、観測4種の種樹で供与と受容が姉妹枝になる。独立正例は計5ブロックで、対照はシンテニーと配列照合で選んだ単一代表コピー。正例との種・コピー数の分布差が残る。図の95%区間は各群の名目二項区間。

![通常探索での6手法の方向付き再現率と垂直継承対照の偽陽性率](validation/natural-hgt-20261111/natural-hgt-search-recall-fpr.png)

[通常探索の図 PDF](validation/natural-hgt-20261111/natural-hgt-search-recall-fpr.pdf) · [率と分母](validation/natural-hgt-20261111/natural-hgt-summary.json) · [出力樹・履歴とコマンドのアーカイブ](validation/natural-hgt-20261111/pilot-run-evidence.zip)

### 固定樹での補足比較

初期遺伝子樹を固定した場合、対照偽陽性はGeneRax DTLとaioi DTLで *Alloteropsis* 9/24、*Cuscuta* 19/24。aioi DTLXではそれぞれ0/24と6/24だった。転移を扱う3手法の回収は各群3/3と1/2。固定樹の結果は、根とトポロジーが同じ場合の差を調べる補足として掲載する。[固定樹と通常探索の比較図 PDF](validation/natural-hgt-20261111/natural-hgt-recall-fpr.pdf)
