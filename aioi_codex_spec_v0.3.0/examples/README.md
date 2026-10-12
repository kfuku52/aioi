# 合成入力fixture

4種・5コピー。A1とA2は種Aの別遺伝子座と仮定したparalogです。

AA/DNA/codonのファイルは同じ合成coding配列から作った12アミノ酸/36塩基の短い入力です。入力形式やモデル処理のsmoke test用であり、科学的な精度・性能を評価するデータではありません。指定初期樹が生物学的な真の樹であることも意味しません。

`species.nwk`の枝長は相対時間で、全tip=0、root age=2です。`species_metadata.tsv`のageはこの時間を再掲し、coalescent_lengthは独立した任意の例示値です。両単位は変換可能とは仮定しません。X1初期版の共通ηはcoalescent_lengthを使いません。

`species_quality.tsv`は合成値であり、実際のBUSCO測定結果ではありません。Cだけは直接ρ=0.6を指定しています。

実装後のインターフェース例：

```bash
aioi validate --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk \
  --alignment examples/family.aa.fasta \
  --mapping examples/gene_to_species.tsv \
  --datatype aa --model 'LG+G4' --species-units time \
  --species-quality examples/species_quality.tsv
```
