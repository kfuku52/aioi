# GCC15・FMA対応の修正（0.1.12-dev）

0.1.11の[GitHub CI](https://github.com/kfuku52/aioi/actions/runs/40202308314)は、AVX関数の`always_inline` target mismatchでコンパイルに失敗した。GCC15.2で`-march=x86-64-v3`を使うと再現し、default baselineでは元コードも通る。GCC15全般の障害とは扱わない。

`target("avx,no-fma")`を`target("avx")`へ変更し、x86のBEAGLE/Coreと数値referenceを`-ffp-contract=off`で統一した。FMA命令セット機能を無効化する指定とinline側の必要条件の衝突を避けつつ、乗算・加算の融合を防ぐ。[GCCのFP contraction指定](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html#index-ffp-contract)。globalなAVXやfast-mathは追加せず、runtime AVX検出とscalar経路を維持する。ARMの算術設定は変更しない。

| GCC15.2 compile probe | 元コード | 修正後 |
|---|---:|---:|
| default baseline | 成功 | 成功 |
| x86-64-v3 / FMA有効 | target mismatch | 成功 |

Linux x86_64-v3のRelease61/61、Debug-O1 ASan/UBSan/LSan関連13/13が通過した。Macの通常62/62、reference込み75/75、全Debug-O1 ASan/UBSan62/62（leak検査off）、installed version/history/trace契約も通過。実0.1.12で既存の全五手法560/560を新規実行し、reuse/import0、共通success組112/112・20family。共通60秒wall上限は同じ消費CPU時間や評価回数を意味しない。[全readout](five_method_comparison.md)、[source・compiler・実行証拠](validation/beagle-gcc15-repair-20261026.json)。

最初の配布検証は、検証sourceを`benchmarks/results/`配下に置いたためcollectorの既存パス変換に衝突した。sourceをignored `.validation/`へ移し、入力hashを維持して同じentrypointを再実行した。失敗ログも保存する。GCC15の検証用compilerは補助Linuxに隔離したconda-forge15.2で、製品依存へ追加していない。

この修正にはnative葉projectionの追加最適化を含めない。そちらの比較元・候補には同じ互換修正を適用し、別のIntel測定として扱う。FMA有効baselineの旧native算術とはfusionの扱いが異なるため、その条件で以前とbit一致するとは主張しない。公開モデル・入力形式・保存データ契約は維持する。物理的pre-AVX環境とIntel再配置配布は未検証。
