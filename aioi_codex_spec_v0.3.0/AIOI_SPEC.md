# aioi — Codex実装仕様書

**正式名称：aioi**  
**表示名：aioi**  
**配布名・標準実行名：`aioi`**  
**仕様バージョン：0.3.0 / 作成日・更新日：2026-10-09（Asia/Tokyo）**
**実装形態：C++20 + CMakeによる独立ネイティブCLIパッケージ。nwkit連携・Pythonラッパーは実装しない。**

> この文書は実装要求と検証計画であり、完成したソフトウェアのマニュアルではない。
> `MUST`は必須、`SHOULD`は原則採用、`MAY`は任意を表す。
> 文書中の既定値は、ユーザーが数値を指定していない箇所についての設計上の既定案である。
> 新しいX1モデルの確率核と逆向き再帰は小規模の厳密有理数テスト済みだが、DTLとの数値的統合、生物学的較正、樹形探索の精度、速度は未検証である。
> 該当する受け入れ試験を通過するまでは、それらを実証済みとして扱わない。

## 0. 最初に読むこと

aioiは、**固定された1本の根付き種系統樹と、1本の初期遺伝子系統樹**を用い、1遺伝子ファミリーのアラインメントから遺伝子樹の樹形・根・置換数単位の枝長を探索するCPU用CLIである。

配列尤度と、duplication / transfer / loss（DTL）、原因を限定しない樹形不一致（X）、不完全検出の観測過程を接続した確率モデルを用いる。Xは**ILSを生物学的に特定する変数ではない**。種樹との不一致をすべてDTLへ押し込まないことが目的である。

実装の優先順位は、**確率モデルの正しさ > 出力の意味の正確さ > 再現性・障害時の安全性 > CPU性能 > 周辺機能**とする。速さのために未正規化スコアへ置き換えない。

この仕様に従って実装を開始し、未実装機能を黙って簡略化しない。各段階の完了はテスト証拠を伴って報告する。前段階だけが完成した場合には、aioi全体を完成と呼ばない。

### 0.1 確定済みの実装形態

ユーザーの決定は、**C++の単独パッケージとし、nwkitとの接続は行わない**ことである。本版では次を固定する。

- 計算コアだけでなく、CLI、入力処理、最適化、出力、checkpoint/resumeまでaioiのC++実装内で完結させる。Rust版やPython版へ変更しない。
- 独立したソースツリー、CMakeビルド、テスト、リリースを持つ。nwkitのサブコマンド、プラグイン、Pythonラッパー／バインディング、wheel、依存パッケージとしては実装しない。
- Python、Rust toolchain、nwkitがない環境で、通常のCMakeビルドとインストール済みCLIの実行を成立させる。ビルド済み配布物の実行にはC/C++コンパイラも要求しない。
- 同梱のPython数学oracle・fixture検査は**開発・検証専用**として残す。製品コードへの組込み、実行時の呼出し、標準ビルドへの必須化はしない。
- 外部ワークフローが標準CLIと結果ファイルを利用することは妨げないが、特定ツール用のアダプターや連携コードの実装は本依頼に含めない。

**「単独」は他のワークフローパッケージから独立しているという意味であり、BEAGLEや監査済みネイティブライブラリの利用禁止、または完全static linkの義務を意味しない。** 必要な共有ライブラリ・プラグインは配布側で解決する。

本改訂v0.3.0ではユーザー指定に従って名称・標準コマンド・内部識別子をaioiへ統一する。§3〜§10の科学モデル、BUSCO由来の観測過程、X1の数式、入力・出力の科学的意味、および付録AのDTL再帰は変更しない。出力schemaでは名称識別子と説明のみを変更し、データ構造・科学的定義は維持する。仕様文書の版0.3.0は完成したソフトウェアのreleaseではなく、出力schema_versionも自動的には変更しない。

### 0.2 確定した名称と識別子

正式名称・表示名・配布名・標準実行名を、すべて小文字の**aioi**に統一する。接尾辞付きの実行名や旧名の互換aliasを標準成果物にしない。英語の略語展開は本依頼で指定されていないため、新しい正式展開を作らない。

| 対象 | 採用する識別子 |
|---|---|
| ソフトウェア名・配布名・CLI | `aioi` |
| CMake project・実行ファイルtarget | `aioi` |
| 内部C++ライブラリtarget | `aioi_core` |
| C++ namespace・include配置 | `aioi` / `include/aioi/` |
| プロジェクト固有CMakeオプション接頭辞 | `AIOI_` |
| 開発用参照試験オプション | `AIOI_ENABLE_REFERENCE_TESTS` |
| run JSONの`software_name` | `aioi` |
| run JSON Schemaの識別子 | `urn:aioi:schema:run:0.1.0` |
| 仕様の正本 | `AIOI_SPEC.md` |

仕様・README・help・ログ・CLI例・配布レシピ・schemaの名称を一致させる。出力schemaの構造版は引き続き`0.1.0`とし、文書版`0.3.0`と混同しない。未公開の設計変更なので旧名への互換aliasやcheckpoint互換を新たな実装要件にしない。既存の実装・出力が渡されている場合は、その存在を確認して保全し、必要な移行だけを別記する。

この改訂はユーザー指定名称の反映であり、外部レジストリの予約・商標確認・網羅的な同名検索を行ったという主張ではない。詳細は`NAME_POLICY.md`を参照する。公開時に実際の配布制約が判明しても、名称へ接尾辞を勝手に追加せず、その事実を未解決事項として報告する。既存の無関係な実行ファイルを上書きしない。

## 1. 固定要求とスコープ

| ID | 要求 |
|---|---|
| RQ-01 | 種樹は既知・根付き・固定。種樹そのものを探索しない。 |
| RQ-02 | 入力系統樹は種樹1本＋初期遺伝子樹1本。多数ファミリー、多数bootstrap樹、事後分布樹を要求しない。 |
| RQ-03 | 必須追加入力は単一ファミリーのアラインメントと遺伝子→種の対応表。潜在樹Hは内部状態であり入力させない。 |
| RQ-04 | 同一種の複数配列は原則として異なる遺伝子座のparalog。allele・isoformを自動的にparalogと同定する機能は持たない。 |
| RQ-05 | 個別遺伝子のduplication、個別HGT、lossを扱う。WGDや交雑ネットワークは初期版の対象外。 |
| RQ-06 | 原因非限定の樹形不一致Xをモデル化する。XをILSの確証として報告しない。 |
| RQ-07 | ゲノム由来とトランスクリプトーム由来を混在可能とする。種ごとの完全性・検出確率入力は任意。 |
| RQ-08 | DNA・アミノ酸・コドンの置換モデルとASRVを必須とする。コドン入力を翻訳してAAモデルで代用しない。 |
| RQ-09 | 典型規模は50種・100配列、最大目標は1,000種・10,000配列。いずれも1回に1本の遺伝子樹。 |
| RQ-10 | CPUのみで実用動作。製品CLIはGPU・Python・Rust toolchain・nwkitを要求しない。ビルド済み配布物の実行にコンパイラを要求しない。 |
| RQ-11 | 主成果物は最良と評価された遺伝子樹と、その代表的reconciliation。探索全体の大域最適性は保証しない。 |
| RQ-12 | C++20 + CMakeの独立パッケージとする。CLIと全解析処理をC++で実装し、BEAGLEを配列尤度バックエンドの第一候補とする。 |
| RQ-13 | プロジェクトはMITライセンスを既定案とする。配布コードへのGPL/AGPLソースのコピー・翻訳・リンクを採用しない。比較用の別実行環境は分離する。 |
| RQ-14 | 外部ワークフローが利用可能な汎用CLI・ファイル契約を提供する。GeneGalleon等への依存や固有アダプターを追加せず、それらのリポジトリも変更しない。 |
| RQ-15 | 分岐年代とcoalescent unitsを区別する。coalescent unitsを絶対時間や相対年代として読み替えない。 |
| RQ-16 | 任意の「配列尤度とreconciliationスコアの重み」を自由最適化することを基本モデルにしない。 |
| RQ-17 | 同じモデル内の履歴は和を取り、最大履歴スコアで周辺確率を代用しない。 |
| RQ-18 | 最大規模でも全潜在樹の列挙を本番アルゴリズムとしない。列挙は小規模oracleに限定する。 |
| RQ-19 | nwkitとの接続は実装しない。nwkitのサブコマンド、Pythonラッパー／バインディング、プラグイン、wheel、nwkit依存を追加しない。 |
| RQ-20 | 独立したconfigure/build/test/install/releaseを提供する。通常のCMakeビルドはPython・Rust toolchain・nwkitなしで成功させ、Python oracle等は明示的な開発用経路へ分離する。 |
| RQ-21 | 名称・標準実行名は小文字の`aioi`に統一する。内部target・CMakeオプション・schema・配布例は§0.2と一致させ、接尾辞や旧名aliasを標準化しない。 |

### 1.1 初期版の対象外

完全なMSC/DTL+MSC、種枝ごとの集団サイズの推定、introgressionネットワーク、WGD、遺伝子内組換え・domain別樹、allele phasing、自動orthogroup作成、アラインメント作成、GUI、クラウド計算、GPU必須高速化は対象外。Xを導入しても、これらの機構を推定したことにはならない。

nwkit連携、Python API・ラッパー・バインディング、Rust実装、他ツール用アダプター、外部公開C/C++ SDK・安定ABIの提供も本実装の対象外とする。BEAGLEのC APIを呼ぶ内部C++アダプターは、この禁止に含まれない。

複数の独立ファミリーを連結して1本の遺伝子樹にする回避策は禁止する。内部の探索候補樹を多数生成することは、RQ-02に反しない。

## 2. 実装基盤とライセンス

### 2.1 言語と配布

C++20 + CMakeを採用し、aioi専用の独立ソースツリーからビルドする。標準バイナリはLinux x86-64、Linux aarch64、macOS arm64を必須ターゲット、macOS x86-64を追加ターゲットとする。CPU機能を実行時判定し、AVX2等がないCPUにも少なくともportable fallbackを用意する。

利用者はビルド済みバイナリ、配布パッケージ、またはコンテナを実行する。コンパイラはビルド環境にのみ必要である。動的ライブラリ・BEAGLEプラグインの依存を同梱またはパッケージで解決し、実行時の自動ダウンロードはしない。

#### 2.1.1 コンポーネント境界

```text
ユーザー／汎用shell・ジョブスケジューラ
    ↓ 標準コマンドラインと入力ファイル
aioi                               C++ネイティブ実行ファイル
    ├── CLI・入力検証・出力・resume   C++
    └── aioi_core                    内部C++ライブラリ
          ├── 樹形探索・最適化・cache・並列制御
          ├── DTL + X1 + observation model
          └── SequenceLikelihoodBackend
                └── BEAGLE CPU backend
```

`aioi_core`はコード共有・単体テストのための内部ライブラリとし、同じプロジェクトで実行ファイルへリンクする。Pythonやnwkitを介して呼び出す構成にしない。ユーザー向けの安定インターフェースはCLI、入力・結果ファイル、終了コード、checkpoint契約であり、内部C++ ABIの安定性は約束しない。

NNI/SPR候補の生成・採点・採否、枝長・率の最適化、reconciliationの動的計画法、cache更新はすべて同じネイティブ実行内で完結させる。候補ごとの外部プロセス起動や、Python/Rustへの計算委譲を行わない。

#### 2.1.2 ビルド・テストの独立性

製品の通常ビルドはC/C++コンパイラ、CMake、選択したネイティブビルドツール、および固定したネイティブ依存物だけで成立させる。Python、pip、Cargo、Rustコンパイラ、nwkitを必須化しない。ソースからBEAGLEをビルドする場合も同じ条件を適用し、Pythonを必要とする任意の依存物ドキュメント生成等は通常ビルドから分離する。

CMakeオプションを以下のように定義する。

| オプション | 既定 | 契約 |
|---|---|---|
| `BUILD_TESTING` | `ON` | C++単体試験・ネイティブCLI試験をCTestへ登録。Pythonを要求しない。 |
| `AIOI_ENABLE_REFERENCE_TESTS` | `OFF` | 明示的に`ON`の場合のみ開発用Python oracleと追加検証依存を要求する。見つからない場合は不足を明示する。 |

Pythonの必須探索、Pythonによる製品コード生成、pipによる製品のビルド起動を通常のconfigure/build/installに入れない。ビルド時に生成が必要なコード・データはC++/CMakeで生成するか、検証可能な生成物をソースに含める。

以下は**実装後に満たすべきコマンド契約**であり、本仕様書一式だけで実行できることを意味しない。依存物の固定・配置手順を実装時のREADMEへ記載する。

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
cmake --install build --prefix /desired/install/prefix
/desired/install/prefix/bin/aioi --version
```

独立数学oracleは専用の開発環境／CIジョブで引き続き実行する。通常ビルドから切り離すことを、数学的検証を省略する理由にしてはいけない。各マイルストーンの数学的な完了条件は従来どおり必須である。

#### 2.1.3 配布物と実行時依存

主要成果物は、独立したソース配布、対応OS/CPU別のビルド済みネイティブパッケージ、CPU用コンテナとする。conda/Homebrew等のレシピはネイティブCLIを導入する任意の配布補助であり、Pythonパッケージ化の代用にしない。PyPI/wheel、`pip install`、`nwkit[...]`による導入やnwkitプラグインは実装しない。

ビルド済みパッケージは`bin/aioi`、必要なネイティブ共有ライブラリ・BEAGLE CPUプラグイン、実行時データ、LICENSE/THIRD_PARTY_NOTICESを含めるか、各依存物を明示的なパッケージ依存として解決する。依存解決をユーザーのPython環境、コンパイラ環境、別の系統解析ツールのインストールに依存させない。

実行時のライブラリ／データ探索がビルド元の絶対パスやカレントディレクトリに依存しないようにする。OS標準runtimeを含む必要条件は明記し、単一ファイル化・完全static linkを義務にはしない。コンテナのビルド段階と実行段階は分離し、実行段階にコンパイラ・Python・Rust・nwkitを要求しない。

依存解決後の解析実行にネットワーク通信は不要とする。検証済み配布物・チェックサム・依存一覧を作成するが、外部へのrelease公開やレジストリ登録は別途の明示的な許可なしに行わない。

### 2.2 BEAGLE採用の条件

BEAGLEの現行LICENSEはMITであり、C APIにCPU・状態数・速度カテゴリ数等の指定がある[R4–R6]。ただし、これだけで任意バージョンの全依存物や全モデルの挙動を保証しない。

Codexは最初に以下を実施する。

1. 採用する**不変のタグまたはコミットSHA**を決める。`master`の追随を依存解決の既定にしない。
2. LICENSE、使用する各CPUソース、リンク対象、同梱依存物を監査し、`dependencies.lock.json`と`THIRD_PARTY_NOTICES`へ記録する。
3. 4・20・61状態、および標準以外の遺伝暗号による状態数で、CPU-only likelihoodテストを行う。
4. `BEAGLE_FLAG_PROCESSOR_CPU`等の実際に存在するAPIをヘッダーで確認し、CPU-onlyを要求する。GPUがなくても成功することをCIで確認する。
5. BEAGLEのバージョン・リソース名・精度・実効スレッド数を結果へ残す。

BEAGLEはモデル文字列の解析、Q行列の定義、枝長・モデルパラメータの最適化、樹形探索まで代行するライブラリとは扱わない。

GeneRax・libpllは参照・比較対象であり、既存のAGPLコードを名称や言語だけ変えてコピーしない[R7–R8]。コンパイラや独立した試験ツールのライセンスと、製品へ取り込むソースのライセンスを混同しない。

### 2.3 バックエンド分離

少なくとも以下の境界を置く。

```text
SequenceLikelihoodBackend
  initialize(alignment, state_model, rate_model, resource_limits)
  evaluate(tree, branch_lengths, site_selection=all)
  branch_derivatives(edge)
  apply_move / rollback_move
  invalidate_model / invalidate_branches

ReconciliationBackend
  build_species_context(species_tree, time_metadata, observation_model)
  update_parameters(dtl_parameters)
  leaf_inside(gene_id)
  raw_join(left_inside, right_inside, label_sets)
  origin_integral(inside)
  evaluate(gene_tree, discordance_model)
  traceback_representative(...)
```

`raw_join`は以下で定義する双線形演算Bを実装する。メソッド名だけ作って定数やダミーのlikelihoodを返す実装を合格にしない。小規模の独立reference likelihoodを試験専用に用意する。

## 3. 統計モデルの契約

### 3.1 変数

- S：固定根付き種樹。必要に応じ年代・coalescent unitsを別属性として保持する。
- A：観測アラインメント。
- m：観測遺伝子IDから種への写像。種ごとの観測コピー数もここから得る。
- G：探索対象の根付き遺伝子樹の樹形。
- b：Gの置換数単位の枝長。種樹の時間とは独立に最適化する。
- θ：置換モデル・サイト間速度変異パラメータ。
- R：DTL生成履歴。検出されないコピーやその履歴も含み得る。
- H：Rから**検出されたコピーだけを残し、単一観測子孫のノードを抑制した**潜在コピー樹。HとGの観測葉集合・種対応は同一である。
- ρ_s：現存コピーが解析入力に含まれる確率。
- η：X1樹形不一致チャネルの共通パラメータ。
- C：ファミリーのascertainment条件。既定は「少なくとも1コピーが検出された」。

Xを検出前の全コピー樹へ作用させるモデルと、検出後のHへ作用させるモデルは異なる。**初期版は後者に固定する**。

### 3.2 最適化対象

\[
\mathcal J(G,b,\theta,\phi,\eta)
=P(A\mid G,b,\theta)\,
P_{\rm DTLX}(G,m\mid S,\phi,\rho,C),
\]

\[
P_{\rm DTLX}(G,m\mid S,\phi,\rho,C)
=\sum_H \sum_R
 P_{\rm DTL}(H,R,m\mid S,\phi,\rho,C)
 K_\eta(G\mid H).
\]

ログ目的関数は`log_sequence + log_reconciliation`。両項をサイト数・葉数で割らず、1ずつ足す。正則化を選ぶ場合のみ、別項`log_parameter_prior`を加えてMAPまたはpenalized criterionと表示する。

これは潜在履歴H,Rを周辺化した**joint tree criterion**であり、G・bまですべて積分した配列だけの周辺尤度ではない。GeneRaxも配列尤度とreconciliation尤度の積を用いるので、積を取ること自体をaioi独自の新規性と呼ばない[R9]。

### 3.3 Ascertainment

DTL生成過程の起点分布をqとし、起点状態xから検出コピーがゼロになる確率をE_xとする。既定条件Cの正規化定数は

\[
Z_C=\mathbb E_{x\sim q}[1-E_x].
\]

無条件の観測樹確率をZ_Cで割る。Z_CはDTLパラメータとρに依存するため、率の最適化中に省略しない。Xは葉数を変えないので、Z_Cにηは入らない。

**観測された種別コピー数mを既定でさらに条件づけない。** コピー数や欠測の情報を勝手に消さない。複数種以上・複数コピー以上を必須とするファミリー選別については、将来の別ascertainmentモデルとして扱う。初期版は`at-least-one`と、明示指定の`none`のみを実装し、実際の上流選別がそれ以上である場合は制限として記録する。

### 3.4 葉ラベルとコピーの交換可能性

paralogを含むため、系統樹の左右の順序や、同一種コピーへのID付与で確率が変化してはいけない。

観測n_sコピーのIDを、その種の検出コピーへ一様に割り当てるラベルモデルを用いる。順序づけられた子系譜へのID割当てを足すDTL再帰を使う場合、最終的な無順序ラベル付き樹の確率には

\[
1/\prod_s n_s!
\]

の換算が必要となる。**この係数は採用する木の測度・再帰規約と一緒に導出し、既存式へ無条件に追加しない。** 本仕様の付録Aは、子系譜の両割当てを足す規約で書く。

本番では階乗によるoverflowを避け、各クレードaについて`c(a)=∏_s n_s(a)!`でスケーリングする。a,bを結ぶ演算の係数は

\[
r(a,b)=\frac{c(a)c(b)}{c(a\cup b)}
=\prod_s {n_s(a)+n_s(b)\choose n_s(a)}^{-1}.
\]

対数階乗・疎な種別カウントで計算する。スケーリングした再帰に最終階乗をもう一度掛けてはいけない。同一種2コピーのone-species birth processを最初のoracleにする。

### 3.5 根の起点とファミリー起源

起源より前や、起源からそもそも到達しない種枝にlossを作らない。起点は潜在変数として和／積分を取る。

- **undated**：根の祖先枝を含む種樹の枝集合に固定の起点事前分布q_eを置く。既定は一様。`--origin crown`を比較モードとして用意する。
- **dated**：有限長のroot stemを含む枝×時間上で、一様なbranch-time densityを既定案とする。stem長は入力値を優先し、未指定時は種樹のcrown heightと同じ長さを固定の計算上の既定とし、警告・結果に記録する。これは推定年代ではない。`--stem-length`で上書きできる。
- 種樹のcrown heightがゼロのdated入力は、正の明示stem長等がない限り拒否する。

起点事前分布・stem長は1ファミリーから自由推定しない。stem設定の感度を診断できるようにする。起点分布を変えた解析は異なるモデルである。

## 4. DTLバックエンド

### 4.1 共通意味

duplicationは1系譜から2系譜、lossは系譜の消滅、transferはdonorに1系譜を残しrecipientに1系譜を追加する**非置換型HGT**とする。置換型HGT、未サンプリングdonor種のghost-processは初期版に含めない。種樹に含まれないdonorを推定したように表示しない。

種分岐ではコピーを両子種枝へ継承する。検出されない子孫をEで積分し、観測樹で見えないspeciation/duplication/transfer等をすべて「1 loss」と置き換えない。

### 4.2 undatedモデル

coalescent unitsしかない入力にも対応するため、独立したundated確率モデルを必須とする。このモードの枝長は年代ではなく、HGTの全履歴時間整合性も保証しない。

各種枝eのコピーに、次イベントS/D/T/Lの確率を置く。正のpropensity d,t,lを使う場合、recipient候補がある枝では

\[
p_{S,e}=1/(1+d+t+l),\quad
p_{D,e}=d/(1+d+t+l),\quad
p_{T,e}=t/(1+d+t+l),\quad
p_{L,e}=l/(1+d+t+l).
\]

recipient候補がない枝はt_e=0として、分母も再計算する。Sは内部種枝なら両子枝へ進むイベント、末端種枝なら検出過程への到達である。ρはその末端の検出確率として適用する。

recipient候補は、donorと同一でも祖先・子孫でもない種枝とする。候補間は一様。この制限は同時代性の十分条件ではない。未年代樹を後から年代樹と称してはならない。

再帰式と線形内部演算は付録A.1。多型分枝過程が無限の子孫を正の確率で生成する領域を、通常の正規化された有限樹モデルとして用いない。平均子孫行列のスペクトル半径が1未満の領域を採用し、パラメータ探索でもこの条件を検証する。単に反復計算が止まったから正規化済みとは判断しない。

このモデルのd,t,lは、年代あたりのイベント率ではない。JSONでも`undated_propensities`とし、datedの`rates_per_time`と区別する。

### 4.3 datedモデル

時間を過去向きのtで表し、有限の種枝上で連続時間の多型birth-death-transfer processを用いる。duplication率λ、loss率μ、transfer総率τ。transfer先は同じ時刻に生存している他の種枝に一様とする。候補がゼロのときはtransfer hazardをゼロにする。

年代順のepochsと、その中の同時代の枝を用いて、Eと観測樹inside値のODEを積分する。付録A.2に参照式を示す。イベント時間を独立に後付けするのではなく、生成過程内で時間整合性を確保する。

crown heightを内部で1へ正規化してよいが、率とstem長も一貫して変換し、出力では元単位との対応を記録する。crown-age scalingとcoalescent-unit conversionを混同しない。

粗い時間格子は数値近似であり、新しい生物学的イベントではない。積分許容誤差を小さくしたときの収束試験を必須とする。丸めや時間境界の解釈によって非同時代transferが通らないことを検証する。

### 4.4 機能選択

`--dtl-mode auto`は、明示的な時間情報があればdated、coalescent unitsまたは樹形だけならundatedを選ぶ。Newickに数値枝長があるだけでは時間と仮定しない。ユーザーが`--dtl-mode dated`を明示したのに時間情報が不足していれば、エラーで終了する。

## 5. 種ごとの完全性と観測モデル

### 5.1 末端条件

\[
\rho_s=P(\text{その現存コピーが解析入力に含まれる}\mid s).
\]

末端の空観測確率は`E_s(0)=1-ρ_s`、その種に対応する1葉の観測条件はρ_sとする。dated/undatedで同じ検出の意味を保つ。

BUSCO等の完全性をlossイベント率そのものへ掛けない。`1-completeness`をloss確率とは呼ばない。低完全性での欠測は、モデルが許す範囲で非検出によって説明しやすくなる。

### 5.2 `species_quality.tsv`

UTF-8、タブ区切り、ヘッダー付き、1種1行。最小例：

```tsv
species	source	completeness	detection_prob
A	genome	0.98	NA
B	transcriptome	0.72	NA
C	transcriptome	NA	0.60
D	genome	0.95	NA
```

許可カラム：

| カラム | 型・意味 |
|---|---|
| `species` | 種樹葉名と完全一致する必須ID。 |
| `source` | `genome`, `transcriptome`, `mixed`, `other`, `unknown`。 |
| `completeness` | 汎用指標。0〜1。対象コピーの検出率として使う未較正proxy。 |
| `detection_prob` | 0〜1。ρの直接指定。あればproxyより優先。 |
| `busco_complete` | C。0〜1。 |
| `busco_single` | S。0〜1。単独ではcompleteと同一視しない。 |
| `busco_duplicated` | D。0〜1。S+DからCを計算できる。 |
| `busco_fragmented` | F。0〜1。別保存。 |
| `busco_missing` | M。0〜1。整合性確認用。 |
| `busco_n` | マーカー数。記録用であり、ρの事後精度の有効標本数として自動利用しない。 |
| `busco_lineage`, `busco_version` | 比較可能性と来歴の記録。 |
| `assessed_input` | 実際に評価したゲノム・予測遺伝子・転写産物集合など。 |
| `notes` | 任意文字列。解析値に使わない。 |

空欄と`NA`は欠損。NaN/Inf、範囲外、重複種、種樹にない種を拒否する。パーセントは自動判定しない。`98`を`.98`へ黙って換算しない。

優先順位：`detection_prob` > `completeness` > `busco_complete` > `busco_single + busco_duplicated` > 明示された既定値。completenessとBUSCO Cが同時にあって異なる場合は、選択元と差を警告する。CとS+Dの不一致は丸め許容幅0.002を超えればエラーとする。

BUSCOはC=S+Dを用い、Dを不完全性とは扱わない。公式のC/S/D/F/M分類を参照する[R10]。BUSCO由来の場合のみ、`--fragmented-weight w`により`ρ=C+wF`を選択可能とし、0≤w≤1、既定w=0。値が1を超えた場合はエラーであり、黙ってclipしない。汎用completenessにはFを重複加算しない。

### 5.3 未指定・矛盾の処理

- 品質ファイルなし：従来型の`ρ_s=1`仮定で実行できる。結果に`observation_mode=complete-assumption`と警告を記録する。
- 品質ファイルあり、ある種の値なし：`--default-detection`が指定されていなければエラー。
- ρ=0なのにその種の観測配列がある：不可能な観測としてエラー。epsilonへの置き換えは禁止。
- ρ=1：厳密値として扱う。BUSCO100%をそのまま使うと検出漏れを許さない強い仮定になることを警告する。
- 種樹に存在するが配列がない種：削除しない。欠測・loss推定の対象として残す。

### 5.4 生物学的な解釈の限界

BUSCOマーカー回収率は一般遺伝子や各paralogの回収確率と同一ではない。特に転写産物は組織・条件依存であり、同一ファミリー内のコピーの検出も独立とは限らない。初期版はspecies-level Bernoulli samplingという明示的近似を採用する。

1ファミリーからρ_s、枝別loss率、X率をすべて自由推定しない。BUSCOのnを独立コピー検出試行とみなし、過度に狭いBeta priorを自動生成することも禁止する。

### 5.5 lossと未検出をどう出力するか

空観測確率Eとは別に、同じDTLパラメータで全種ρ=1とした`E_ext`を計算すると、「現存子孫自体がゼロ」の確率を得られる。特定の潜在系譜が状態xに存在し、観測子孫がないという条件の下で、

\[
P(\text{現存子孫ゼロ}\mid\text{観測子孫ゼロ},x)=E^{\rm ext}_x/E_x,
\]

\[
P(\text{現存子孫あり・全て未検出}\mid\text{観測子孫ゼロ},x)
=(E_x-E^{\rm ext}_x)/E_x.
\]

E_x=0の状態にはこの比を定義しない。これらは**潜在系譜と状態を条件づけた確率**であり、無条件の「その種でlossが起きた確率」ではない。後者を出すなら、潜在系譜・状態の不確実性も周辺化する必要がある。

「現存子孫あり・全て未検出」でも、一部コピーの生物学的lossが同時に起こり得る。表示名を`no_loss`にしない。推定起源より前の種にはこの空系譜説明を作らない。

## 6. X1：正規化された非重複NNIチャネル

### 6.1 目的と制限

X1は原因非限定の局所的な樹形不一致モデルである。DTLで得た観測コピー樹Hから、同じ葉を持つ遺伝子樹Gを生成する確率核Kを定義する。

**モデル核Kと、推定の探索moveを混同しない。** 探索は広いSPR等を使用できるが、Kは以下の固定生成規則に従う。

X1は任意の深い不一致を1段で表せるモデルではない。連続する重複ブロック・多層のX・種枝に依存したηは将来拡張とし、実装せずに対応済みと表示しない。特定の機構を知らないことを理由に、任意の樹形誤差が全て正しく吸収されるとも主張しない。

### 6.2 生成規則

η∈[0,1]をファミリー共通とする。Hを根から再帰的に処理する。

1. 葉ならそのまま返す。
2. ノードuの内部子ノードの数をm∈{0,1,2}とする。
3. m=0ならcherryをそのまま返す。
4. m>0の場合、確率1−ηでuでは変更しない。両子部分木に再帰する。
5. 確率ηで、内部子vをm個から一様に選ぶ。uとvを1ブロックとして消費する。
6. Hの局所形を`((A,B),C)`とすると、`((A,C),B)`と`((B,C),A)`のどちらかへ1/2ずつで変更する。
7. 境界部分木A,B,Cの根から再帰する。消費したu,vには再度チャネルを適用しない。

各内部ノードは高々1つの選択ブロックに属する。同じGに至る複数の生成履歴は異なる潜在履歴なので確率を加算する。単に重複した樹形だからといって1履歴分へ削除しない。

この生成規則により、各段階の分岐確率の和が1であることと、境界での再帰から、

\[
\sum_G K_\eta(G\mid H)=1,
\quad K_0(G\mid H)=\mathbf1[G=H]
\]

が成り立つ。3葉の場合は一致1−η、2つの不一致それぞれη/2である。この3葉式を重複する全tripletへ独立に掛ける実装は禁止する。

### 6.3 DTLへの結合：逆向きinside再帰

B(U,V)を、**1つの観測される内部ノードを、子部分木のinside関数U,Vから組み立てるDTLの対称双線形演算**とする。Bは観測されない系譜をEで積分し、空観測を伴う伝播も含む。B自身はXを適用しない。Bはdatedでは時間関数を、undatedでは種枝ベクトルを引数とする。

F_gを、観測部分木gへX1で写る全潜在HのDTL重みを足したinside値とする。葉は通常のDTL leaf inside。

gの根の子がl,rの場合、まず

\[
F_g^{(0)}=c_0(g)B(F_l,F_r),\qquad
c_0(g)=\begin{cases}1&m(g)=0\\1-\eta&m(g)>0.\end{cases}
\]

次に、gの根の各内部子vについて、その2子をA,B、vの兄弟をCとする。この各分解`g=((A,B),C)`に対して、以下を加算する。

\[
F_g = F_g^{(0)}+
\sum_{v\text{ internal child}}
\left[
\frac{\eta}{2(1+I_B)}B\bigl(B(F_A,F_C),F_B\bigr)
+
\frac{\eta}{2(1+I_A)}B\bigl(B(F_B,F_C),F_A\bigr)
\right],
\]

ここでI_AはAが内部部分木なら1、葉なら0、I_Bも同様である。

**分母は潜在Hの内部子数から来る。観測gの内部子数を一律に流用すると誤る。** 内側のBで新たなX再帰を行ってはならない。それは同じブロック内の重複変換になる。

葉ラベルの階乗スケーリングを用いる場合、全Bをクレード集合付き`B_{a,b}`として実装し、§3.4のr(a,b)を含める。入れ子の仮想クレードA∪C等はG上の実在ノードでなくてもよい。

### 6.4 なぜ全潜在樹の列挙が不要か

no-block履歴は最初の項に、block履歴は出力側の内部子と2つの逆NNI配置に分割できる。DTLのbranching independenceとBの双線形性により、境界部分木の全潜在履歴の和をF_A,F_B,F_Cへまとめられる。

この代数表現では、各観測内部ノードの式に基本Bを最大9回含む。**これはwall-clockが9倍以内という証明ではない。** datedの時間状態数、線形ソルバー、キャッシュ、メモリ帯域、パラメータ更新等の費用を別に評価する。単純な有限次元ベクトルへ置き換えるとdatedの時間依存を失うため、その近似を隠さない。

### 6.5 同梱参照テストの範囲

`reference/verify_x1_channel.py`はPython標準ライブラリだけを使う独立数学oracleであり、aioiの実装ではない。1〜6葉、η=0,1/4,2/3,1について、無順序根付きラベル樹を全列挙した。6葉は945樹形。全24条件・4,280樹形×η組合せについて、次をFractionによる厳密有理数で確認した。

- 各HについてKの総和=1、非負、葉集合保存、η=0で恒等写像。
- 任意の対称・非負・非結合的な2状態双線形演算で、全Hに対する明示和と上記inside再帰が一致。
- 同一種paralogの階乗スケーリングあり／なしの双方で一致。

結果は`reference/verification_result.json`。**この試験はDTLの生成過程、ODE、undated固定点、モデルの実データ妥当性を検証していない。** Codexは実DTL演算Bに置き換えて同じ比較を再実施する。

### 6.6 推定・解釈

既定はηの1パラメータを推定し、`--x-rate fixed:<value>`で固定できる。0と1も厳密な候補として扱う。開始値の例は0, 0.05, 0.2, 0.5。枝別ηは初期版では推定しない。

η=0はaioi内の同一DTLモデルへの復帰テストである。GeneRaxと数値的に同じモデル・値になることまでは意味しない。

HGTとXは識別できない場合がある。Xが真のHGTを吸収する副作用を必ずベンチマークする。Xイベント数をILSイベント数と呼ばない。

## 7. 置換モデルとASRV

### 7.1 状態モデル

1回の解析は1種類の状態空間とする。異なるdatatypeを同じsite内に混ぜない。独立ファミリーを1樹へ連結しない。partition機能は将来拡張可能な内部設計にするが、初期版の必須機能ではない。

| datatype | 初期版必須 |
|---|---|
| DNA | JC、HKY、GTR。IUPAC曖昧状態対応。 |
| AA | LG、WAG、JTT。基準頻度、経験頻度`+F`、頻度最適化`+FO`。 |
| CODON | GY94、MG94。標準遺伝暗号を必須、遺伝暗号表を交換可能。 |
| 共通 | 可逆Q、P(t)、枝長最適化、経験頻度・推定頻度の出所記録。 |

モデル名の似た別モデルへ黙って置換しない。数値表は出典・配列順序・ライセンスを記録し、単体試験で照合する。モデル名に対応する配列順序をソースコード依存で曖昧にしない。

### 7.2 Qの規約

Q_ij≥0（i≠j）、Q_ii=−Σ_{j≠i}Q_ij、πQ=0、可逆ならπ_iQ_ij=π_jQ_ji。Qは`−Σ_i π_i Q_ii=1`に正規化する。P(t)=exp(Qt)。枝長bはこの基準とASRV規約に対応する期待置換数／site。

コドンで1塩基だけ違うi,jについて、仕様上のGY94は`q_ij ∝ π_j κ^(transition) ω^(nonsynonymous)`、MG94は`q_ij ∝ π_(position,target nucleotide) κ^(transition) ω^(nonsynonymous)`と定義する。2塩基以上の同時変化は0。停止コドンを状態空間から除き、残ったπを正規化する。モデル変種の混同を避けるため、`docs/substitution_models.md`に原論文・厳密式を記載してから実装する。

GY94はF1X4/F3X4/F61、MG94はF1X4/F3X4を初期版の必須組合せとする。MG94+F61等、定義していない組合せは拒否する。経験F3X4と最適化F3X4を同一扱いしない。ωやκは最適化可能とする。

### 7.3 ASRV

- `+Gk`：shape α>0のGammaをk等確率区間へ分割し、区間内条件付き平均を代表速度とする。`+G`は`+G4`の別名。
- `+Rk`：FreeRate。カテゴリ重み正、和1、速度非負、加重平均速度1。速度順に並べラベル交換を抑える。`+R`は`+R4`の別名。
- `+I`：速度0の成分を追加する。変動成分は全カテゴリを合わせた加重平均速度1となるようにスケールする。
- GammaとFreeRateの同時指定はエラー。+I併用時の識別性と境界張り付きを診断する。
- 正確な数値規約、カテゴリ数、速度・重みを出力する。別ソフトとの比較は同じ率・枝長規約に変換してから行う。

`+G`は速度のサイト間変異であり、ωのサイト間変異モデルを意味しない。branch-site selection testやω mixtureは初期版対象外。

### 7.4 入力検査

同一アラインメント長、重複IDなし、遺伝子樹・対応表・配列ID集合一致を必須とする。配列を黙って削除・追加しない。

DNAの曖昧塩基はstate mask、`-`/`?`は欠測とする。AAのB/Z/Jは対応する標準アミノ酸集合、Xは全状態。U/O/*は選択モデルが定義しない限りエラー。

コドン入力はaligned nucleotide FASTAで、長さが3の倍数。フレームは入力で確定済みとする。全コドンギャップは欠測。部分コドンギャップ・明確な内部stopは既定でエラー。全配列で共有する末端stop列の除去は明示オプションに限る。曖昧コドンは適合するsense codon集合に展開し、空集合ならエラー。

全欠測配列や全欠測アラインメントは既定で拒否する。元サイト位置への対応を保持する。site pattern圧縮は同一モデル・同一state maskに対してのみ行い、頻度を尤度に正しく掛ける。

## 8. パラメータ最適化と樹形探索

### 8.1 最適化するもの

Gの樹形、根、b、θ、ファミリー共通DTLパラメータ3個、η1個。ρ・種樹・枝別集団サイズ・起点事前分布は固定。DTLなし／DL／DTL／DTLXの比較モードを用意する。

率・propensityは0を許すモデル軸と、正の対数パラメータを分ける。数値上限・下限は結果に記録し、上限へ張り付いた解を内点最適としない。datedの率の初期探索範囲案はcrown height=1換算で0〜100とし、上限到達を明示する。undatedは分枝過程の有限性条件を優先する。

共通DTLパラメータだけでも1ファミリーでは識別性が弱い場合がある。固定値モード、推定モード、プロファイル診断を設ける。既定MLモードに隠れたpriorを入れない。MAPモードは使用分布・パラメータを出力する。

### 8.2 交互最適化

1. 入力検査とパラメータの初期化。
2. 入力樹について枝長・置換パラメータを最適化する。
3. その樹から短い配列単独局所探索を行ってよい。ただし元入力樹も内部seedとして保持する。
4. 同一DTLX目的関数で根・樹形・枝長を探索する。
5. θとDTL/ηを更新する。モデルパラメータが変わると関係するキャッシュを全無効化する。
6. 最終候補を全サイト・指定精度で再評価し、全枝長を再最適化する。

履歴や外部bootstrapから得たclade集合だけを探索可能範囲にしない。ASE/CCP入力を必須にしない。初期樹にないsplitを生成できることを試験する。

### 8.3 探索move

基本はNNI、次に局所SPR、探索停滞時に遠距離SPR。候補の近似順位付けは許可するが、採択は常に全サイトの配列尤度＋同じDTLXモデルの評価で行う。

少なくとも以下を別々に制御する。

- move候補の件数・半径・遠距離探索割合。
- 候補枝長の局所最適化予算。
- 最終的な全枝長最適化。
- DTL数値解法の精度。

配列尤度だけ／reconciliationだけで全候補を切り捨てない。両方の改善候補と一定数の探索的候補を残す。近似screeningを使った結果はheuristic searchであり、全探索完了とは表示しない。

### 8.4 根の探索

初期遺伝子樹は根付き・無根のどちらも受け付ける。種樹の根は固定、遺伝子樹の根は既定で探索する。可逆・非時計モデルでは同一無根樹の再根付けで配列尤度が不変である性質を利用する。

`--root-search all|adaptive|fixed`を用意し、既定adaptive。小規模では最終的な全候補根の検査を行い、大規模では適応的候補と明示予算を用いる。候補根を省いた場合はその事実を報告する。X1が根付きチャネルであるため、reconciliationのroot cacheは配列側と同一扱いにしない。

### 8.5 数値的な採択

候補と現在樹の目的関数が数値誤差より明瞭に異なる場合にのみ採択する。差が誤差帯内なら精度を上げて再評価し、それでも同点ならcanonical split順等で決定する。推定されたsolver errorを「厳密な上界」と偽らない。

best-so-far状態は常に保持する。乱択の探索的移動を用いても、最終出力をそれまでの最良解より悪くしない。同じモデルパラメータ条件で比較し直す必要があることに注意する。

## 9. 入力ファイルと時間単位

### 9.1 必須ファイル

`--species-tree`：Newick1本。根付き。各種葉名が一意。種樹の枝長0や同時分岐は勝手に微小正値へ置換しない。初期版はbinary species treeを必須とし、polytomyは明示的な未対応エラーとする。後で無根化・ランダム二分化しない。

`--gene-tree`：Newick1本。同じファイルに複数樹があればエラー。無根binaryの場合のtrifurcating root表現と、真のpolytomyを区別する。一般polytomyは既定で拒否し、明示的な決定的二分化オプションだけを許す。

`--alignment`：aligned FASTA。DNA・AA・CODONを明示可能。datatype autoは曖昧なケースで推測せずエラーにする。

`--mapping`：ヘッダー`gene\tspecies`のTSV。各geneはちょうど1回現れ、speciesは種樹に存在する。

### 9.2 時間メタデータ

`--species-units time|coalescent|topology`を用意する。枝長の意味を宣言しない場合はtopologyとして扱い、`unused_species_branch_lengths`を記録する。

`time`の場合、全現生tipのage=0を既定とし、枝長から内部node ageが整合的に復元できるか検査する。親age≥子ageを満たし、全root-to-tip距離が許容誤差内で一致しなければ、明示node age表または修正を要求してエラー終了する。自動ultrametric化はしない。

`--species-metadata <TSV>`で、補助TSVとして`species_node_id`, `age`, `coalescent_length`のカラムを許す。年/Ma/相対時間はラベルとして記録し、内部正規化を出力する。同じ1本の種樹に複数属性を持たせるもので、3本目の入力樹ではない。

coalescent_lengthだけのときはundated DTLを使う。X1初期版は共通ηのため、その長さは保存されるがX1確率には使わない。この点を警告・結果・helpへ記載し、枝長を利用した完全なILSモデルを実装したように見せない。

## 10. CLI契約

標準形：

```bash
aioi infer \
  --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk \
  --alignment examples/family.aa.fasta \
  --mapping examples/gene_to_species.tsv \
  --datatype aa --model 'LG+G4' \
  --species-units time --dtl-mode auto \
  --reconciliation DTLX --discordance-model X1 \
  --species-quality examples/species_quality.tsv \
  --threads 16 --memory-limit 16GiB --seed 1 \
  --prefix result/family
```

DNA例は`--datatype dna --model 'GTR+G4'`、コドン例は`--datatype codon --model 'GY94+F3X4+G4'`。

必須サブコマンド：

| command | 役割 |
|---|---|
| `infer` | 樹形・根・枝長・モデルを推定する。 |
| `evaluate` | 指定樹を評価。既定で樹形を変更しない。パラメータ最適化は明示。 |
| `validate` | 全入力・モデル組合せ・単位を検査する。 |
| `quality from-busco` | BUSCO summary JSON/textから品質TSVを作る。BUSCO本体を実行しない。 |
| `resume` | checkpointの整合性を確認して再開する。 |
| `models` | 実際に対応するモデル・組合せを一覧化する。 |
| `resources` | 使用可能なBEAGLE CPUリソース等を表示する。 |
| `--version` | バージョン・commit・バックエンド・schema版を表示する。 |

`simulate`はベンチマーク用の開発ツールとして実装する。科学的に未検証のモデルを通常CLIの既定値にしない。

代表的なオプション：`--x-rate auto|fixed:0.1`, `--dtl-parameters <JSON>`, `--parameter-mode ml|fixed|map`, `--default-detection`, `--fragmented-weight`, `--origin`, `--stem-length`, `--ascertainment`, `--root-search`, `--max-evaluations`, `--max-rounds`, `--time-limit`, `--checkpoint-every`, `--solver-tolerance`, `--force`。

未実装・未定義オプションは明確なunsupportedエラーとする。例えば`--discordance-model X2`を受理してX1を実行してはならない。

## 11. 出力契約

### 11.1 ファイル

```text
<prefix>.gene_tree.nwk
<prefix>.latent_tree.nwk
<prefix>.reconciliation.json
<prefix>.events.tsv
<prefix>.species_quality.used.tsv
<prefix>.diagnostics.json
<prefix>.run.json
<prefix>.search.jsonl
<prefix>.checkpoint/...
<prefix>.completed.json       # 正常完了時だけ最後にatomic write
```

Newickの枝長は置換数単位。イベント時間と混ぜない。潜在Hの枝に配列進化の推定枝長を転記しない。

### 11.2 reconciliationの意味

最終Gのスコアは全H,R,X履歴の和で求める。一方、可読な出力は**代表的なtraceback derivation**とし、その選び方を記録する。

`traceback_mode=viterbi_derivation`の場合、離散表現上の代表履歴であり、H単独のmarginal MAPや、連続時間の全履歴に対する厳密なMAPとは限らない。連続時間の密度最大値と離散ビンの確率最大値を比較しない。datedでは時間を積分したイベント・時間区間の代表表現を用い、ビン幅を明示する。

H上にD/T/speciation等を配置し、H→GのXブロックを別オブジェクトで示す。GとHの異なるノードをインデックスが同じという理由で対応づけない。XをG上のduplicationへ偽装しない。

隠れた完全非観測の全系譜を1件ずつ確定イベントとして列挙しない。それらは積分された履歴であり、必要なら期待値・空観測説明として出力する。

### 11.3 ID・schema

全JSONに`schema_version`、`software_version`、`model_id`を含める。run記録の`software_name`は小文字の`aioi`とし、同梱schemaの`urn:aioi:schema:run:0.1.0`と一致させる。種枝IDは入力node名または葉集合由来の安定ID、G/Hのノードは別namespaceとする。葉集合ハッシュにはcollision検出を設ける。内部配列indexだけを永続IDにしない。

`events.tsv`の最低カラム：

```text
event_id  event_type  latent_node_id  species_branch_id  donor_branch_id
recipient_branch_id  time_lower  time_upper  trace_support_kind
conditional_probability  notes
```

Xは別の`discordance_blocks`に、HとGの局所split、3境界クレード、モデル名X1を保存する。species branchに一意に置けないXに架空の枝IDを与えない。

event probabilityは、何に条件づけた値か必ず付記する。代表1履歴の有無を0/1のposterior probabilityとして出力しない。計算していない確率はnull。

### 11.4 diagnostics

最低限、以下を含む。

- `log_sequence`, `log_reconciliation`, `log_ascertainment_correction`, `log_parameter_prior`, `objective_value`。reconciliationに含めた補正を二重加算しない。
- 置換モデル、率カテゴリ、DTLパラメータの意味・単位、η、ρ、origin、stem、条件C。
- 推定値の境界張り付き、平坦なプロファイル、HGT/Xの代替説明などの診断。未実施なら未実施と表示。
- `likelihood_mode`: `summed_X1`等。近似履歴数打切りを行ったなら、その方法と状態を記録。
- `search_exhaustive=false`、seed、候補数、採択数、root探索範囲、停止理由。
- 入力checksum、実際の実行引数、依存version、CPU情報、threads、runtime、peak RSS。
- missingness proxyと利用した元値、未指定仮定、species branch lengthsの使用／未使用。

JSONにNaNやInfを書かない。数理的に−∞のスコアはnullと`feasible=false`の組で表現する。

同梱`run.schema.json`はpreflight完了後にモデルと入力が確定したrun記録の最低契約である。入力が存在しない等の早期validation failureでは、そのschemaを満たすために架空のchecksumやモデルを作らず、stderrと別の`error.json`に要求引数・エラーコード・内容を記録する。

### 11.5 終了コード

| code | 意味 |
|---|---|
| 0 | 指定した完了条件で正常終了。大域最適性を意味しない。 |
| 2 | 入力不整合。 |
| 3 | 未対応機能・未定義モデル指定。 |
| 4 | 数値解法の失敗・不正確性。 |
| 5 | メモリ等の資源不足。 |
| 6 | 予算上限で終了し、best-so-farはあるが正常完了条件は未達。 |
| 130/143 | SIGINT/SIGTERM。可能ならcheckpointと部分結果を保存。 |

途中結果は`status=budget_exhausted`または`interrupted`とする。ユーザーや外部ワークフローがコードの配布成功・CLI起動成功・部分結果生成だけで、そのファミリーの推定完了と誤認しないよう、completed markerを最後に書く。特定ツール用の連携コードは不要であり、この契約はaioi単独のCLI・結果ファイルとして検証する。

## 12. CPU高速化とメモリ

### 12.1 データ構造

安定整数IDと連続配列による木を使う。NNI/SPRの試行はtransactional move logとrollbackで行い、樹全体を毎回コピーしない。postorder、親子、LCA、種集合等は必要な範囲で再構築する。

CLVは方向・枝長・モデル・site blockのversionで管理する。reconciliationはGの部分木、仮想X1クレード、種文脈、ρ、DTL、ηの依存関係で管理する。SPRの影響は祖先経路へ広がり得るため、常にO(1)とは仮定しない。

### 12.2 Transfer集約

datedではepoch内の全recipient和を用い、donor自身を引く等で一様recipient選択を高速化する。undatedでは全枝和からancestor/descendant集合を除く演算を、DFS区間和・root path和等で計算する。

recipientごとに任意の重み行列を導入すると集約できない場合がある。初期版でその機能を追加しない。全gene node×donor×recipientの三重ループを標準経路にしない。

### 12.3 X1状態

X1は入力Gにない仮想クレードの一時inside値を必要とする。同じ境界クレードの組合せは再利用可能だが、ηを二度適用してはならない。raw B値とchannel-applied F値を型または明確なタグで区別する。

全潜在Hを生成する参照コードは本番CLIで選べないようにするか、厳しい葉数上限付き`--debug-reference`に限定する。

### 12.4 メモリ計画

internal nodes約10,000、unique patterns=1,000、rate categories=4、double 8 bytesのとき、1方向CLVだけで概算は

- AA20状態：10,000×1,000×4×20×8 ≈ 6.4 GB。
- CODON61状態：同じ条件で≈19.52 GB。

方向別、scratch、行列、reconciliation状態は別である。GiB表記とは区別する。

起動前に推定メモリを計算し、`--memory-limit`に従いsite-block streaming・LRU cache・scratch再利用を選択する。site blockごとに正確な尤度を合算できるようscale factorを管理する。threadsごとに全CLVや全DTL表を複製しない。

datedでは「種枝×時間格子」の状態数Mが大きくなり得る。Mを実測・報告し、常に種数Sと同程度とは主張しない。

### 12.5 並列化

BEAGLE内並列、候補並列、reconciliation並列で1つのCPU予算を共有する。nested oversubscriptionを避ける。典型50種100遺伝子では並列化の起動費用にも注意する。

予算はwall timeだけでなく候補数・sweep数で指定できるようにし、再現性のある比較に用いる。

## 13. 数値安定性・再現性・安全な実行

DTLにはlog-spaceまたは明示scaleを使用する。X1の正の項の和に`logsumexp`等を使い、確率0は厳密に扱う。underflow回避を理由に不可能履歴へ小さい確率を与えない。

undatedの固定点は最小非負解を選び、線形inside方程式の残差と有限性条件を検証する。datedはE・insideを同じ時間規約で積分し、許容誤差・positivity・境界を検査する。ODE solverで生じた実質的な負値を黙って0へclipしない。

乱数seed、候補列挙順、tie-breakingを固定できるようにする。同じバイナリ・CPU・スレッド数・評価回数予算では結果を再現する。異なるCPUやスレッド数では浮動小数差があり得るため、bitwise一致を無条件に保証しない。

checkpointは入力ハッシュ、モデル、枝長、最良状態、乱数状態、探索queue、依存versionを含む。書込みはatomic rename。キャッシュの保存は任意だが、復元できない場合は再計算する。入力やschemaが違うcheckpointを黙って再開しない。

既存出力は`--force`なしで上書きしない。SIGTERM時に長い計算の次の安全地点で保存する。解析実行時のネットワーク通信、telemetry、外部サービス依存は導入しない。

### 13.1 C++実装の安全性

ネイティブ資源とBEAGLE handleはRAIIで管理し、手動の所有権移動や例外経路での解放漏れを避ける。木は§12の整数ID・配列を基本とし、配列再確保をまたぐ無効な参照を保持しない。cacheの世代・依存キー、move logの寿命、並列実行時の共有／排他を明示する。

対応するCI環境でAddressSanitizer・UndefinedBehaviorSanitizerを用いた試験を実行する。ThreadSanitizer等の競合検査は対応環境と依存ライブラリの制約を記録して実施する。検査不能な経路や、未実行の検査を合格と表示しない。数学的oracle、full recomputationとの照合、失敗系試験はこれらの検査とは別に必要である。

## 14. リポジトリ構成案

以下は**独立したaioiリポジトリのルート**である。nwkit配下のモジュールやサブパッケージとして配置しない。

```text
CMakeLists.txt
CMakePresets.json
cmake/
LICENSE
THIRD_PARTY_NOTICES
dependencies.lock.json
README.md
AGENTS.md
include/aioi/
src/
  cli/ io/ tree/ sequence/ observation/
  reconciliation/undated/ reconciliation/dated/
  discordance/ search/ numerics/ checkpoint/
tests/
  unit/ property/ reference/ integration/ regression/ packaging/
reference/                         # 開発専用Python oracle。製品runtime外
benchmarks/
  manifests/ generators/ runners/ reports/
schemas/
examples/
docs/
  model.md  substitution_models.md  file_formats.md
  algorithms.md  validation.md  limitations.md  implementation_status.md
  building.md  packaging.md
packaging/
  native/ containers/ conda/ homebrew/
```

Pythonは独立した開発用oracle・benchmark生成・仕様書検査に限って使用してよい。通常の製品ビルド・インストール・全CLIサブコマンドには必須化しない。pybind11、PyO3、maturin、Python拡張用build設定、nwkitアダプターを追加しない。内部`aioi_core`とCLIは同一CMakeプロジェクトで構築する。

既存aioi作業ディレクトリでは、AGENTS.md・build設定・ユーザー変更を調べ、上書きせず整合させる。渡された場所がnwkit等の別プロジェクトである場合は、そのコード・build設定を改変せず独立した作業場所を確保し、その境界を報告する。外部リポジトリの作成・pushは本依頼の許可に含まれない。

## 15. 必須テストと合格基準

### 15.1 数学・確率

| ID | 試験 | 必須の合格条件 |
|---|---|---|
| T-P01 | X1 forward | 1〜6葉全樹・η複数値で行和1、非負、葉集合保存。 |
| T-P02 | X1 inverse | 同梱oracleと、C++のinverse再帰が一致。 |
| T-P03 | DTL+X1 | 実DTLのBを使い、少数種・少数葉の全H和と一致。 |
| T-P04 | X=0 | 同じaioi DTLバックエンドへ戻る。 |
| T-P05 | D/T/L=0 | 決定的種分岐・samplingの解析解と一致。 |
| T-P06 | labeling | 同一種2/3コピー、左右子交換、ID置換で正しく同値。 |
| T-P07 | ascertainment | 適切な有限列挙＋tail boundまたは既知解析解で全観測分布の質量を検証。固定観測mについての和を勝手に1にしない。 |
| T-P08 | sampling | 固定パラメータ下でρ低下に伴い空観測確率Eが非減少。loss/未検出の比は明示条件付きで解析例と一致。 |
| T-P09 | time | 非同時代HGTの確率0。年代単位の一貫変換で同じ値。 |
| T-P10 | hidden history | 観測されないtransfer、duplication、speciationを含む和がreferenceと一致。 |
| T-P11 | undated finite | 許されないsupercritical域を拒否。最小固定点を求める。 |
| T-P12 | origin | 起源より前の種へ確定lossを作らない。origin事前とstemの変更を結果に反映。 |

X1の抽象演算テストはexact Fractionである。DTLの浮動小数oracleは許容誤差を事前定義し、小規模ログ確率差の目標を1e-8、一般的なbackend/reference差を1e-7とする。dated積分は許容誤差をtightenして値が収束することを別に確認する。達しない場合、理由なしに基準を緩めて合格にしない。

### 15.2 配列尤度

Q、stationarity、detailed balance、P(0)=I、P(t)の行和、枝長の微分を検査する。DNA/AA/codon、Gamma/FreeRate/+I、欠測・曖昧状態、頻度規約について、固定樹・固定パラメータの独立pruning実装と照合する。

有限差分と解析微分の比較、再根付け不変性、サイトパターン圧縮前後一致、site streaming有無一致、枝長変更後のcache invalidationを含める。大規模では許容誤差をサイト数で適切に評価し、桁だけを比較しない。

### 15.3 探索とソフトウェア

小規模な全候補樹探索と比較し、探索の取りこぼしを測定する。ヒューリスティックが全例で大域解へ到達する保証はしない。バグと探索不足を区別するため、固定候補集合の採点一致を必須とする。

無作為NNI/SPR 10,000回程度のapply/rollback後に木の不変量と全再計算との差を試験する。cached / full recompute、checkpoint前後、threads、メモリ上限の複数設定で検証する。

入力不一致、複数初期樹、未指定時間単位、部分品質表、BUSCO値不整合、ρ=0観測あり、codon stop、未対応モデル、書込み失敗、SIGTERM等の失敗系を必須とする。

### 15.4 独立パッケージの受け入れ試験

これらは実装後に実行する試験であり、仕様書の構文チェックだけで合格にしない。

| ID | 試験 | 必須の合格条件 |
|---|---|---|
| T-B01 | 独立ソースビルド | 固定ネイティブ依存物を準備し、Python・pip・Rust/Cargo・nwkitが利用できない環境でconfigure/build/installが成功する。 |
| T-B02 | ネイティブ試験 | `BUILD_TESTING=ON`、`AIOI_ENABLE_REFERENCE_TESTS=OFF`で、同じ環境のCTestが実際のC++／CLI試験を実行する。ゼロ件・全skipを成功の代用にしない。 |
| T-B03 | クリーン実行 | 配布物と明記済みOS/runtime依存だけの環境で、コンパイラ・Python・Rust/Cargo・nwkitなしに`--version`、`validate`、`evaluate`、`infer`、checkpoint/resumeを試験する。全datatypeのsmoke testと正常・部分・失敗の終了コードを確認する。 |
| T-B04 | 配布物の依存解決 | 開発用ライブラリ探索パスを除去し、ビルド元と異なるprefix・作業ディレクトリからCPU BEAGLE、同梱データ、共有ライブラリを正しく解決する。 |
| T-B05 | 開発用oracleの分離 | 通常ビルドはPythonを探索・呼出ししない。別CIジョブではPython oracleを実行し、実際のC++結果／実DTLとの比較証拠を保存する。数学試験を省略しない。 |
| T-B06 | nwkit・binding非依存 | source/build/packagingを検査し、nwkit import・呼出し・依存宣言・固有アダプター、Python binding、wheel作成経路が製品にないことを確認する。禁止事項や履歴中の名前の出現は違反にしない。 |
| T-B07 | C++安全性と配布記録 | 対応環境のsanitizer結果、OS/CPUの対応表、依存manifest、配布物checksumを保存する。検査済みの範囲と未検証のtargetを分ける。 |
| T-B08 | 名称・インターフェース一貫性 | `bin/aioi`、help/version、CMake target・オプション、include/namespace、配布レシピ、run JSONの`software_name=aioi`を検証する。接尾辞・旧名aliasを標準生成しない。名称が同じというだけで無関係な既存プログラムを上書きしない。 |

依存物の準備・配布用ビルド・実行環境を分け、どの段階に何が必要だったかを記録する。パッケージ管理ツール自身の実装言語と、aioiのbuild/runtime依存を混同しない。T-B03はPATHを変えただけの自己申告ではなく、実際に対応環境で解析を実行した記録を必要とする。

## 16. ベンチマーク設計

### 16.1 生物学的精度

自作X1モデルからのデータだけを評価しない。次を分離する。

1. DTLのみ。
2. ILSのみ（独立したMSC simulator）。
3. DTL+ILS。MLMSC等の独立モデルを参照[R11–R12]。
4. 少数の真のHGTを含む強い不一致。
5. transcriptome様の欠測。独立検出と、同一ファミリー内相関欠測の双方。
6. 置換モデル誤指定、長枝、異質な組成、短いアラインメント。
7. 1層X1では説明できない連続・深い樹形不一致。

RF距離だけでなく、D/T/Lのprecision・recall、loss対未検出の較正、真のHGTをXへ吸収した率、誤った高支持の変更、root誤差を測る。生データ、seed、真値、設定を保存する。独立simulatorのライセンスは試験環境として管理する。

### 16.2 規模と速度

必須規模は50種100配列、200種500配列、500種2,000配列、1,000種10,000配列。aligned lengthとunique pattern数を必ず別記する。DNA/AA/codonで別々に測る。

公平な速度比較ではGeneRaxの対応モデルに限定し、同じ初期樹、アラインメント、CPU、threads、計算機占有条件を用いる。GeneRaxのAPIやCLIを推測せず、固定バージョンのhelpで確認してrunnerを作る。

aioi sequence-only、DTL、DTLX、undated/dated、cache on/offの時間を分解する。異なるjointモデルのスコア値の大小を精度指標としない。

**CPUでGeneRaxと同程度以上の速度を目標とするが、これは未測定の性能保証ではない。** 典型規模での総時間・中央値・分布・peak RSSを報告する。最大規模は指定メモリ内での完遂を必須目標とし、toy referenceだけで「10,000配列対応」と呼ばない。

## 17. 実装マイルストーン

各段階は次段階への依存を持つ。実装を一度に巨大な差分として作らない。

| milestone | 成果物 | 完了条件 |
|---|---|---|
| M0 | 独立C++20/CMake scaffold、依存audit、ネイティブCLI validate、model.md、開発用X1 oracle | T-B01/02の基盤、単独build/CI成功。Python/Rust/nwkit非依存と引用・LICENSE・入力規約が明示される。 |
| M1 | DNA/AA/CODON配列尤度、ASRV、枝長最適化、reference | T-sequence一式。少なくとも各datatypeのE2E evaluate。 |
| M2 | undated DTL、sampling、origin、ascertainment、label規約 | T-P05〜08,10〜12。raw Bの双線形性・全列挙照合。 |
| M3 | X1とundated DTLの厳密なinside統合 | T-P01〜04。全H和と一致。η=0復帰。 |
| M4 | NNI/SPR/root探索、交互最適化、代表reconciliation出力 | 非trivialなE2E infer。cacheとrollback、schema試験。 |
| M5 | dated DTLとX1、時間検査、数値収束 | T-P09、dated全H照合。実時間の時間整合性。 |
| M6 | 大規模CPU最適化、メモリ上限、resume、ベンチマーク | 典型＋最大規模の実測。速度・精度の限界を報告。 |
| M7 | 独立ネイティブ配布、CPU container、汎用CLI・ファイル契約の説明 | T-B01〜08の対象試験。compiler/Python/Rust/nwkitなしのクリーン実行、正常/部分/失敗の区別。nwkit連携・Python bindingは作成しない。 |

M0やM3で数学的問題を発見した場合は、再現可能な反例を保存してモデル・再帰を修正し、全テストを再実行する。検証できない式をparsimonyスコアに置き換えて進めない。モデル上の問題がある機能は`unsupported`のまま残し、検証可能な別モジュールの実装を継続する。

`docs/implementation_status.md`に要求ID、状態、実装箇所、実行したテスト、未解決事項を対応づける。ダミー関数、skipだけのテスト、単にCLIが終了した例を完成の根拠としない。

## 18. Codexに対する禁止事項・作業境界

- C++20の独立パッケージという決定を、Rust実装・Python拡張・nwkit内蔵実装へ戻さない。
- nwkitとの接続・サブコマンド・Pythonラッパー／バインディング・wheel・固有アダプターを作らない。
- Pythonを通常の製品ビルドやCLI runtimeへ導入しない。開発用oracleを出荷する解析実装として呼び出さない。
- GeneGalleon等の別プロジェクトを変更したり、それらをaioiのbuild/runtime依存にしたりしない。
- 1ファミリー入力を勝手に多数ファミリー入力へ変更しない。
- 複数遺伝子樹サンプルを必須にしない。
- 固定種樹を最適化しない。
- XをILSと表示しない。MSC-derivedと根拠なく称さない。
- 未正規化NNI penalty、RF距離、余分なイベントコストをlikelihoodと呼ばない。
- ηの代わりに`α log L_rec`のαを無正規化で最適化しない。
- 近傍の潜在Hだけを候補Gごとに再正規化し、同じモデルの正確な尤度と表示しない。
- best reconciliation scoreをsummed reconciliation probabilityへ代用しない。
- missing配列を自動lossにしない。品質未指定仮定を隠さない。
- coalescent unitsを時間へ読み替えない。
- AAモデルをcodonモデルの代用にしない。
- GPL/AGPLコードを言語変換やリネームで持ち込まない。
- ベンチマーク・正規化・対応規模・対応モデルを未実行なのに成功と書かない。
- ユーザーの既存リポジトリ・データ・出力を無断で破壊・公開しない。
- この依頼を、GitHubリポジトリ作成、push、package公開、外部連絡の許可と解釈しない。

## 19. 出典（科学モデル・依存物）

以下は設計の背景・依存確認用である。X1の生成規則と逆再帰は本仕様の提案であり、これらの文献の既存実装と同一だと主張しない。出典のコードライセンスとアルゴリズムの学術的引用を区別する。

| ID | 一次資料・確認事項 | URL |
|---|---|---|
| R4 | BEAGLE公式リポジトリ。 | https://github.com/beagle-dev/beagle-lib |
| R5 | BEAGLE現行LICENSE、MIT。 | https://raw.githubusercontent.com/beagle-dev/beagle-lib/master/LICENSE |
| R6 | BEAGLE C APIヘッダー。 | https://raw.githubusercontent.com/beagle-dev/beagle-lib/master/libhmsbeagle/beagle.h |
| R7 | GeneRax公式リポジトリ、AGPL-3.0表記。 | https://github.com/benoitmorel/generax |
| R8 | libpll公式リポジトリ、AGPL-3.0表記。 | https://github.com/xflouris/libpll |
| R9 | Morel et al. GeneRax, MBE 2020。 | https://pubmed.ncbi.nlm.nih.gov/32502238/ |
| R10 | BUSCO公式user guide、C/S/D/F/M分類。 | https://busco.ezlab.org/busco_userguide.html |
| R11 | Rasmussen & Kellis 2012、DLCoal/locus-tree生成モデル。 | https://pubmed.ncbi.nlm.nih.gov/22271778/ |
| R12 | Li et al. 2021、MLMSC。 | https://academic.oup.com/sysbio/article-abstract/70/4/822/5970464 |
| R13 | Szöllősi et al. 2013、ALE/reconciliation probability。 | https://pmc.ncbi.nlm.nih.gov/articles/PMC3797637/ |
| R14 | Morel et al. 2024、AleRax、joint likelihood・amalgamation背景。 | https://academic.oup.com/bioinformatics/article/40/4/btae162/7633408 |

出典番号R4〜R14は前版との照合のため維持する。旧名に関する出典R1〜R3と命名検索結果は現行設計から外した。名称の契約は§0.2と`NAME_POLICY.md`に従う。外部資料の記載は設計背景であり、本改訂で依存物の最新状態を再検証したという意味ではない。

---

# 付録A：DTLの参照再帰

以下はこの仕様のラベル規約と観測過程に合わせた**実装用の参照定義**である。既存ソフトウェアの式をそのまま転記したものではなく、Codexは独立シミュレーション・小規模列挙・解析解との比較で検証する。式の実装だけで検証済みにしない。

## A.1 undated

種枝eのrecipient平均を`W_e[x]=Σ_f w_ef x_f`とする。E_eは、eの1コピーから検出葉を全く生じない確率。

\[
E_e=p_{L,e}+p_{D,e}E_e^2+p_{T,e}E_eW_e[E]
+p_{S,e}\begin{cases}
E_{e_l}E_{e_r}&e\text{ internal}\\
1-\rho_e&e\text{ terminal}.
\end{cases}
\]

まずこの最小非負固定点を得る。undatedの有限性は、観測Eの収束だけではなく、生成過程の有限性で確認する。

子系譜へのラベル割当てを両向きに足す、未階乗スケールのinsideベクトルF_gは、

\[
F_g=A_E F_g + t_g + s_{a,b},
\]

を満たす。t_gはgが葉の場合だけ、該当末端種枝に`p_S ρ`を置いたsource。

\[
(A_E x)_e =2p_{D,e}E_ex_e
+p_{T,e}\{x_eW_e[E]+E_eW_e[x]\}
+p_{S,e}I_{e\,internal}\{x_{e_l}E_{e_r}+E_{e_l}x_{e_r}\}.
\]

内部g=(a,b)のbinary sourceは

\[
(s_{a,b})_e=2p_{D,e}(F_a)_e(F_b)_e
+p_{T,e}\{(F_a)_eW_e[F_b]+(F_b)_eW_e[F_a]\}
+p_{S,e}I_{e\,internal}\{(F_a)_{e_l}(F_b)_{e_r}+(F_b)_{e_l}(F_a)_{e_r}\}.
\]

したがって、葉は`L=(I−A_E)^{-1}t`、raw joinは

\[
B(U,V)=(I-A_E)^{-1}s(U,V).
\]

A_EはDTLパラメータ・ρ・種樹が固定なら全gene cladeで共通である。**dense逆行列を明示形成することを要求しない。** matrix-vector適用、共有preconditioner、非負固定点等を用い、残差と誤差を管理する。単なる有限回の打切りを厳密解と呼ばない。

同じ枝の2観測子系譜が生じるduplicationで係数2を使うのはラベル割当て規約による。§3.4で階乗スケーリングしたinsideを使うときはbinary sourceへr(a,b)を掛ける。Sで同一の割当てを2回足してしまわないよう、根付き無順序の木の定義を試験する。

平均子孫行列Mは、Dでeへ2、Tでeへ1とfへ1、内部Sでe_l,e_rへ1ずつを各イベント確率で重み付けする。採用するundatedパラメータ域はspectral radius(M)<1。境界や超臨界域は拒否し、探索で無効候補として扱う。

無条件ラベル付き観測樹確率は、未スケール規約で`Σ_e q_e F_g(e) / ∏_s n_s!`。さらにZ_Cで割る。clade階乗スケール済みなら最後の階乗除算を省く。

## A.2 dated

同一epoch内、過去向き時間tについて、recipient平均をW_eとする。τ_e=τ（recipientあり）、0（なし）、a_e=λ+μ+τ_e。

\[
\frac{dE_e}{dt}=\mu-a_eE_e+\lambda E_e^2+\tau_e E_eW_e[E].
\]

葉または内部観測樹hの未階乗スケールinsideについて、

\[
\frac{dF_{h,e}}{dt}
=-a_eF_{h,e}+2\lambda E_eF_{h,e}
+\tau_e\{F_{h,e}W_e[E]+E_eW_e[F_h]\}
+I_{h=(a,b)}\,Q_{a,b,e},
\]

\[
Q_{a,b,e}=2\lambda F_{a,e}F_{b,e}
+\tau_e\{F_{a,e}W_e[F_b]+F_{b,e}W_e[F_a]\}.
\]

現在時点t=0：末端E=1−ρ、該当種の単一観測葉F=ρ、それ以外0。内部観測樹のtip sourceは0。

種分岐の過去側では、

\[
E_e=E_{e_l}E_{e_r},
\]

\[
F_{h,e}=F_{h,e_l}E_{e_r}+E_{e_l}F_{h,e_r}
+I_{h=(a,b)}\{F_{a,e_l}F_{b,e_r}+F_{b,e_l}F_{a,e_r}\}.
\]

階乗スケーリング時はbinary sourceとbinary speciation sourceにr(a,b)を掛ける。単一観測子孫の伝播項には掛けない。

raw B(U,V)は、この線形inhomogeneous inside ODEをbinary sourceから解いた**種枝上の時間関数全体**である。別々の子部分木の値を違う時刻で掛けてはいけない。関数を時間格子へ保存する場合、補間と積分の誤差も検証対象になる。

origin densityとの積分で全樹確率を得る。`Z_C=∫q(x)(1−E_x)dx`の同じqを使用する。連続時間の未観測イベントの個数に有限上限を付けない限り、有限のevent-history列挙だけでは全確率にならない。

## A.3 確認用解析例

1種・transferなし・lossなし・sampling完全の有限時間pure-birthで、1起点コピーからt後のコピー数Nの分布は幾何型になる。採用式はこの既知の分枝過程の解析解に照合する。特に2コピーの唯一の無順序ラベル樹で、子の両割当てと2!補正が打ち消し合うことを確認する。

undatedの1種・p_L=0・ρ=1、p_D<1/2では、コピー数nの分布は

\[
P(N=n)=\mathrm{Catalan}_{n-1}\,p_D^{n-1}(1-p_D)^n.
\]

この分布と、全ラベル付き樹形の確率の和を比較する。ρ<1ではterminal observed leafをρでthinした確率生成関数で検証する。さらにlossを含む例・複数種・transferを順に追加する。

---

# 付録B：完了報告の最低形式

Codexの各実装報告には以下を含める。

```text
実装したmilestone / 要求ID:
変更した主要ファイル:
実際に実行したbuild/test command:
テスト結果とログ保存先:
数学的・数値的な検証範囲:
未実装または未検証の要求ID:
ベンチマークを実施したか（未実施なら明記）:
互換性・ライセンス確認事項:
独立build/runtime試験（T-B01〜08）の実行範囲・未実行項目:
```

「全体が完成」「GeneRaxより高速」「完全なILSモデル」「10000葉対応」といった表現は、その範囲の受け入れ条件を通過したときのみ使用する。
