# 案12: NNI/SPR候補採点のCPU worker並列化

判定: 今回の本体採用は保留。将来の独立試作には価値があるが、共有オブジェクトへのparallel_forでは実装できない。性能未測定であり、遅いと断定する判定ではない。

## 確認した状態

基準HEAD 2814e623f442e142275b6ba9ccd88cc2b7c87614 とdirty working treeを区別して調査した。両方でSearchModelはSequenceLikelihood&とconst ReconciliationBackend*を保持する。CLIは --threads 1 以外をexit 3で明示拒否する。dirty側には未公開のSearchDeadlineと探索拡張があり、HEADにはない。HEADのshare_root_partialsコンストラクタはdirty側から消えているが、どちらもsequenceオブジェクト共有はthread safeではない。

## 現行実装の障害

1. SequenceLikelihoodはcopy禁止で、単一BEAGLE handle、依存token、partials/matrices、operation/scale scratch、native root/edge message cacheを更新する。evaluate/branch scopeを複数workerで共有できない。
2. ReconciliationBackend::evaluateはconstでも、UndatedDtlはmutableのinside/raw cache、LRU list、shape interning、topology plan、prepared view owner/revision、solver scratch、統計を変更する。clone_parameters/with_parametersはimmutableのspecies/mapping/observation/origin Contextのみ共有し、rate数値状態とcacheを新規構築する。これはworker分離の出発点として使える。
3. CandidateTreeViewはproducerのnext()/破棄で失効する。借用viewを非同期queueへ渡しながらproducerを進めると無効。各jobのTree materializeはO(N)copyとmemoryを増やし、現在のstreamの利点を失う。workerごとの独立iteratorまたは基準Tree+move適用/rollback方式が必要。
4. 同じ候補順に結果をconsumeすればtieの採否/trace順は保てるが、workerごとの異なるcache履歴は同じcache provenanceを保証しない。近接目的値と1e-8閾値でtrajectoryが変わる可能性があり、bit一致/科学的同値を測る必要がある。元順commitだけで厳密同値とは言えない。
5. evaluation capはcoord側が元順でslot予約する必要がある。残量を超える先読みは禁止。例外も元順で公開し、全worker join/破棄をRAIIで保証する必要がある。dirty側のsearch deadlineはthread_localでworkerへ伝播しない。
6. InsideCacheBudget/RootCacheBudget、TimingSession、ProgressSessionもthread_local。既存scopeはworkerへ継承されない。workerごとの設定、集計とcoord側progress、例外cleanupを設計する必要がある。
7. 現cache上限はworker backend単位で、総RSS上限ではない。W個のCLV、solver、最大64MiB inside/128MiB root cache、queueのowned候補を合算する必要がある。cloneの冷間setup/重複cacheとworker数増がスピード利益を相殺し得る。

## 安全な独立試作案

単一coordinatorがparameter generationを固定し、持続poolの各workerが固有sequence/DTL backendと固有move workspaceを所有する。最初はroot scanとrefinement/fittingを直列のままにし、NNI/SPRの固定パラメータ採点のみ並列化する。BEAGLE生成/破棄もbackendの排他所有を維持する。候補にordinalを割当て、残budget以内の小chunkを予約し、score/例外をordinal順にconsumeする。次parameter generationへ進む前にbarrier、cache/model失効を完了する。--threadsは明示opt-inとし、既定1workerの実装経路を保つ。

## 次に必要な実測とgate

- 先に1workerの代表100gene、1000geneのDNA/AA・DL/DTL/DTLXで候補採点の割合をprofileし、Amdahl上限を算出。大木だけでなく小さいstanding入力もcontrolに固定する。
- 1/2/4worker、同一入力・モデル・候補・予算、同一host占有条件で交互反復。cold初期化、persistent pool、warm generation、全CLI wall/CPU、peak RSS、生成/待機/queue、失われたcache hitを含む。
- 公開候補の全score・採否・tree・trace・counter・exit/partial/例外を比較。budgetがchunk境界の前/中/後、同点/負無限尤度、iterator寿命、parameter更新、deadline、worker例外、低memoryを検証。
- native/reference/ASan/UBSan、thread stress/TSanが使える環境でrace検査。BEAGLEの別handle生成/破棄もstress対象とする。
- 採用gateは事前固定したfull-inference条件での利益とRSS基準。4worker対1workerのwall改善をsingle-core改善やmatched CPU時間とは称さない。規定の5手法比較を実binaryで更新し、全失敗/部分/timeout/母数を残す。

## 参照実装箇所

include/aioi/search.hpp SearchModel/SearchOptions、include/aioi/likelihood.hpp SequenceLikelihood、src/sequence/likelihood.cpp Impl、include/aioi/reconciliation.hpp clone_parameters/with_parameters/CacheBudget、src/reconciliation/undated.cpp Impl/evaluate_optimized、src/search/nni.cpp evaluate/scan_nni/scan_spr、src/cli/main.cpp --threads、src/numerics/{timing,progress}.cpp、dirty-only include/aioi/search_deadline.hpp。

本体編集、build、性能測定は行っていない。
