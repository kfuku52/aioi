# main統合とkf-agent-policy適用（2026-10-17 08:06 JST）

元main `f7a7dac`（remote base `09848596f7ec21943987c53031d6771fc2687e84`）へ
`f0bac81`までの実装をmergeし、既存のREADME図/PDF、dated/scaledモデル、SPR公開APIを保全した。
新しい作業branchは作らず、mainから直接pushする。ソフトウェア版は0.1.1-dev、schema0.1.0/spec0.3.0は維持。
実binary SHA-256: `2e80a908a616c9502c32d06ee25a0b1ccf902534d3254df141d1a1760cf588ce`。

kf-agent-policyの公式sync_agents.py --repo aioi --writeで共通policy v10とmanaged skills
（benchmark-performance v3、optimize-github-actions v2、prepare-github-push v4）を適用した。
管理元repositories.jsonにもaioiを登録（commit f2728a7）。共通policy/skill本文は変更しておらず、
artifact別規則に従いpolicy_versionは10のまま。管理元のdelivery checkは固定base5ec95c9に対し成功。
`--repo aioi --check`も成功。リポジトリ固有の元ルールを残し、pushは明示依頼時にmainへ行うと記載した。
自動ML継続は再開しない。

## 統合と修正

- generic ReconciliationBackendと具体UndatedDtlの両ownership APIを維持し、datedのrate scaleと
  既存undatedのanalytic optimizer/候補view/cache budgetを共存させた。
- mainのSPR copy/move、moved-from next、fingerprint mask/衝突の公開契約を残し、内部は
  exact interned topologyと変更frontierを利用する。元mainの全SPR試験を別互換性targetとして保存した。
- NNIのin-place逆操作とfrontierを統合した。最初の自動mergeでconstructorと旧source参照が
  不整合になりnative試験が検出したため、復元済みの単一candidateから読む形へ修正した。
- dated option受理/報告metadataを保持し、未実装のdated/scaled traceback・analytic gradientsはexit3で明示する。
  尤度や検証をdummy/fallbackへ置換しない。history state、schema、原bundle21ファイルは維持。

## 実行した検証

- Release native45/45、ASan/UBSan40/40（detect_leaks=0、LSan成功とは呼ばない）。
  最後のCLI metadata修正後、ASan契約試験10/10を追加再実施した。
- reference ONの57件は53成功、NumPy ABI importで4失敗。CPython3.12用の既存bench-depsを
  CPython3.14が先に読んだことが原因で、互換の3.14 site-packagesを先頭へ置いて4/4再実施成功。
  native45と独立reference12の全項目を満たす。試験/許容誤差/coverageは弱めない。
- 実2310版の凍結48 CLIを照合し、48 Decimal80 wire再計算/48固定状態復元を通過。
  main既存model_idのconstant区分、software_version、別記したメモリbytes以外の科学field groupsはexact。
- standing560/560success（336 fresh native/224 historical exact GeneRax reuse）、scale2timeout/3partial。
  全status/母数/制限/過去timing日付を[5手法readout](five_method_comparison.md)に記載し、
  両独立auditと339 native出力の統合後schema検証を通過した。
- cmake --install後のCLIで0.1.1-devを確認。LinuxとGitHub CIの結果はpush後の別結果で、ローカル成功とは区別する。

CMake/CTest実体はvenv/lib/python3.14/site-packages/cmake/data/bin、Pythonは
`/opt/benchmark/user/worktrees/snapshot/venv/bin/python`を使用。
Releaseはbuild-main-delivery-native（最初reference OFF、その後ON）、sanitizerは別の
build-main-delivery-sanitize（reference OFF、benchmark OFF）。BEAGLE sourceは
615c85312953c7febffc0d79b213d060e5302412を固定。テスト、初期失敗と修正後log、全command、
二つのmerge元sourceと実binary/core/library hashはraw rootへ保存した。

raw root: `/opt/benchmark/user/worktrees/snapshot/validation/main-delivery-20261017`。
reference用PYTHONPATHは`/opt/benchmark/user/miniforge3-arm64/lib/python3.14/site-packages:/opt/benchmark/user/repos/aioi/.bench-deps/python`。
既存のcohort/cacheを移動せず、mainと同一hashのcollector/auditorを元data checkoutから実行した。
その後、現在mainのschemaも全339 nativeに追加適用し、旧schemaだけの成功で済ませない。

原21bundle・固定full6入力・元mainの図4ファイル・c824/b787 artifactsを再照合した。
既存MLの停止/再起動/信号送信、branch保護/設定変更、新規remote、tag/release/PR作成は行わない。
新しい性能倍率は主張せず、前回の大規模prefix RSS約10%増のallocation単位の原因と
full MLの完全収束/最終推定状態による独立再スコアは引き続き未完了である。

[集約証拠](validation/main-delivery-20261017.json)を参照。

## CI依存導入とworkflow検証

reference jobに既存のrequirements-dev.txt/requirements-dated-dev.txtからPython依存を導入する
一行を追加した。native/safety job、push/PR trigger、ubuntu/macOS matrix、permissions、
全CMake/CTestステップを維持し、parsed YAMLの変更差分で確認した。スキップやcoverage削減はない。
optional actionlintは既存のx86_64 executableがarm64 hostで起動できずexit127となり、原logを保存。
構文・イベントの検証はworkflow-audit.jsonのparsed YAML比較を実施した。GitHubのLinux上での
依存resolverとCI実行結果はpush後の別確認で、ここでは成功を主張しない。
