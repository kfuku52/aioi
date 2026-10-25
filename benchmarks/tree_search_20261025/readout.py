"""Create the durable readout only after every recorded gate succeeds."""
from pathlib import Path
from collections import Counter
import json
import os
import re
import statistics
import subprocess
from study import ROOT, HERE, BASE, fair, dump, command


def main():
    kernel = fair.read(BASE / "kernel/summary.json")
    assert kernel["pass_gate"]
    samples = fair.read(BASE / "kernel/samples.json")
    for index, cell in enumerate(kernel["cells"]):
        cell["representative_counters"] = {variant: next(r["result"]["timing"]["counters"] for r in samples
            if r["workload"] == index and r["repetition"] == 0 and r["variant"] == variant) for variant in ("baseline", "candidate")}
    delivery = fair.read(BASE / "delivery.json")
    owner_checks = {}
    for mode, build in (("release", ROOT / "build-tree-search"), ("sanitize", ROOT / "build-tree-search-sanitize")):
        binary = build / "aioi_candidate_owner_audit"
        flags = ["-O3", "-DNDEBUG"] if mode == "release" else ["-O0", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
        command(["/usr/bin/c++", "-std=c++20", "-arch", "arm64", *flags, "-I" + str(ROOT / "include"),
                 HERE / "owner_switch.cpp", build / "libaioi_core.a", build / "lib/libhmsbeagle.1.dylib",
                 "-Wl,-rpath," + str(build / "lib"), "-o", binary], "owner-switch-compile-" + mode)
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0:detect_container_overflow=1:halt_on_error=1", UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
        command([binary], "owner-switch-" + mode, env)
        owner_checks[mode] = fair.read(BASE / ("owner-switch-" + mode + ".log"))
        assert owner_checks[mode] == dict(status="pass", exact_checks=32)
    measured_source = fair.read(BASE / "kernel-product-source.json")
    for relative, digest in measured_source.items():
        archived = BASE / "kernel-product-source" / relative
        assert fair.sha(archived) == digest
        expected = archived.read_bytes().replace(b"0.1.6-dev", b"0.1.7-dev")
        if relative == "CMakeLists.txt":
            expected = expected.replace(b"project(aioi VERSION 0.1.6 LANGUAGES CXX)", b"project(aioi VERSION 0.1.7 LANGUAGES CXX)")
        assert (ROOT / relative).read_bytes() == expected, (relative, "Measured code differs from delivered code")
    equivalence = fair.read(BASE / "equivalence.json")
    panels = {v: fair.read(BASE / ("five-" + v) / "summary.json") for v in ("baseline", "candidate")}
    attempts = {}
    for variant in panels:
        rows = fair.read(BASE / ("five-" + variant) / "results.json")
        attempts[variant] = {}
        for method in fair.METHODS:
            selected = [r for r in rows if r["method"] == method]
            entry = dict(scheduled=len(selected), statuses=dict(Counter(r["status"] for r in selected)))
            for metric in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes"):
                values = [r[metric] for r in selected if r.get(metric) is not None]
                entry[metric] = dict(measured=len(values), median=statistics.median(values) if values else None,
                                     mean=statistics.mean(values) if values else None)
            attempts[variant][method] = entry
    verification = {}
    for variant in panels:
        report = fair.read(BASE / ("verify-" + variant + ".json"))
        if report.get("status") == "verified":
            receipt = fair.read(BASE / ("verify-command-" + variant + ".json"))
            origin = "verifier JSON output"
        else:
            # The first in-flight driver used the report filename for its own
            # receipt. Preserve that receipt and recover the actual checker
            # counts from the verifier's independently captured JSON stdout.
            receipt = report
            report = fair.read(BASE / ("verify-" + variant + ".log"))
            origin = "verifier JSON stdout; initial driver receipt/report filename collision"
        assert report["status"] == "verified" and receipt["exit_code"] == 0
        verification[variant] = dict(report=report, command_receipt=receipt, report_source=origin)
    logs = {}
    for name, count in (("delivery-native-tests", 56), ("delivery-reference-tests", 13), ("delivery-sanitizer-tests", 56)):
        path = BASE / (name + ".log")
        assert f"100% tests passed, 0 tests failed out of {count}" in path.read_text()
        logs[name] = dict(passed=count, sha256=fair.sha(path), receipt=fair.read(BASE / (name + ".json")))
    source = subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard"], cwd=ROOT, text=True).splitlines()
    source = {p: fair.sha(ROOT / p) for p in source if p.startswith(("src/", "include/", "tests/")) or p == "CMakeLists.txt"}
    evidence = dict(base_revision="2814e623f442e142275b6ba9ccd88cc2b7c87614", version=delivery["version"],
                    protocol=fair.read(HERE / "protocol.json"), protocol_sha256=fair.sha(HERE / "protocol.json"),
                    measured_host=fair.read(BASE / "kernel/protocol.json")["host"],
                    compiler_version=subprocess.check_output(["/usr/bin/c++", "--version"],text=True),
                    release_core_flags=(ROOT / "build-tree-search/CMakeFiles/aioi_core.dir/flags.make").read_text(),
                    five_execution_protocols={v: {k: fair.read(BASE / ("five-" + v) / "protocol.json")[k]
                        for k in ("config", "host", "engines", "wall_protocol", "reuse", "input_selection")} for v in panels},
                    product_and_tests=source, delivery=delivery, checks=logs, kernel=kernel, five_method=panels,
                    all_attempt_resources=attempts,
                    measured_kernel_product_and_tests=measured_source,
                    measured_kernel_and_delivery_differ_only_in_version=True,
                    adversarial_owner_switch=dict(results=owner_checks, source_sha256=fair.sha(HERE / "owner_switch.cpp")),
                    independent_five_method_verification=verification, equivalence=equivalence,
                    raw_directory=str(BASE), setup_failure=dict(timed_rows=0,
                    reason="Initial helper dependency inventory failed before timing; original compile receipts and kernel-preflight-failure retained."),
                    initial_kernel_attempt=fair.read(BASE / "kernel-input-validation-failure/failure-summary.json"),
                    raw_hashes={str(p.relative_to(BASE)): fair.sha(p) for p in (
                    BASE / "kernel/protocol.json", BASE / "kernel/samples.json",
                    *[BASE / ("five-" + v) / f for v in panels for f in ("protocol.json", "results.json", "summary.json")])})
    dump(ROOT / "docs/validation/tree-search-20261025.json", evidence)
    lines = ["\n## 実測結果と採用判断\n",
             f"固定した採用基準を通過した。候補採点と探索本体の10条件・120プロセス（warmupを含む）は全件成功し、",
             "全ペアで評価数・尤度checksum・探索停止状態が一致した。10条件×5ペアのscan時間比の幾何平均は",
             f"{kernel['scan_geometric_ratio']:.4f}（新/旧）。以下は条件ごとの5ペアの比の中央値。",
             "探索本体は配列のみ、根固定・枝長最適化offで、共同ML推定の速度を表す値ではない。\n",
             "| 種類 / tips / sites | work数 | 旧scan秒 | 新scan秒 | 新/旧の中央値 | 5ペアの範囲 | 新/旧 peak RSS | 探索停止 |",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for cell in kernel["cells"]:
        w = cell["workload"]
        lines.append(f"| {w[4]} / {w[0]} / {w[1]} | {cell['exact_candidates']} | "
                     f"{cell['medians']['baseline']['scan_seconds']:.6f} | {cell['medians']['candidate']['scan_seconds']:.6f} | "
                     f"{cell['median_ratio']['scan']:.4f} | {min(p['scan'] for p in cell['pairs']):.4f}..{max(p['scan'] for p in cell['pairs']):.4f} | {cell['median_ratio']['rss']:.4f} | "
                     f"{(cell.get('search_state') or {}).get('stop_reason', '固定候補走査')} |")
    lines += ["\nwork数はscan行では候補数、search行では実際の尤度評価数。RSS比は各プロセスのpeakで、キャッシュ容量の理論値ではない。",
              "32配列の2条件は反復間の変動が大きく、一部ペアでは旧版が速かった。小さい条件の速度優位は確定しない。",
              "10000-tip行はprefix。search行のmax-rounds/max-evaluationsはpartialで、収束として数えない。\n",
              "### 最終バイナリのstanding 5手法比較\n",
              f"実測バイナリ: `{delivery['native']['executable_sha256']}`、version `{delivery['version']}`。",
              f"{panels['candidate']['datasets']}入力 / {panels['candidate']['families']} family、共通出力組 {panels['candidate']['common_pairs']}、全手法success組 {panels['candidate']['complete_pairs']}。",
              "既存入力の回帰比較であり、未使用の精度確認データではない。両版とも新規測定し、旧測定の再利用・importは0。",
              "全推定時間は各1反復の記述値で、kernelから全推定の速度優位へ外挿しない。\n"]
    table = ["| 手法 | success / partial / timeout / failed / missing / other | 共通組 RF↓ | 共通組 平均wall秒 | 共通組 平均peak MiB |",
             "|---|---:|---:|---:|---:|"]
    for row in panels["candidate"]["methods"]:
        s = row["statuses"]
        fields = ("success", "partial", "timeout", "failed", "missing")
        counts = [s.get(k, 0) for k in fields]
        counts.append(row["runs"] - sum(counts))
        assert row["reused"] == row["imported"] == 0
        def fmt(value):
            return "—" if value is None else f"{value:.6f}"
        table.append(f"| {row['method']} | {' / '.join(map(str, counts))} | {fmt(row['unrooted_rf_normalized'])} | "
                     f"{fmt(row['wall_seconds'])} | {fmt(row['process_peak_rss_bytes']/2**20 if row['process_peak_rss_bytes'] is not None else None)} |")
    lines += table
    lines += ["\n平均は入力をfamily内で平均し、familyを等重みとする。全試行・非successを含むstatusはevidence JSONに残す。",
              "全試行を含むwall/CPU/peak RSSの測定母数・平均・中央値もevidence JSONのall_attempt_resourcesに別掲する。",
              "同じ60秒上限は同じ消費時間・同じ評価数を意味しない。GeneRaxとaioiの生の尤度をツール間で順位付けしない。\n",
              "### 正しさ・配布検証\n",
              "Release native56/56、開発専用reference13/13、Debug ASan/UBSan native56/56が成功。",
              "macOSではLSanを無効にしており、Linux CI/LSanの成功とは呼ばない。",
              "Python参照試験を有効化してもnative binaryのhashは変わらない。",
              "別prefixへのinstall後、PATH=/nonexistent・loader/Python環境変数なしでversion/help/JSON/history/trace契約を通過。",
              "元仕様bundle21ファイルとmanifestを保全した。\n",
              f"新旧監査: `{json.dumps(equivalence['checks'],sort_keys=True)}`。",
              f"独立SciPy配列尤度と新規fixed-state replayの最大絶対誤差: `{json.dumps(equivalence['maximum_absolute_error'],sort_keys=True)}`。",
              "新旧の樹ファイルはbyte一致。探索traceはsoftware_versionだけを正規化し、数値文字列・順序・評価数を比較した。",
              "kernel測定時と最終配布検証時の全product/test sourceを照合し、版表示以外が一致することも確認した。",
              "同じrevision番号で枝長状態の異なる2生成器を交互に評価する追加監査も、ReleaseとASan/UBSanで各32件のビット一致比較に成功した。",
              "全5手法の実行key・全出力inventory・schema・独立RFも検証した。\n",
              "以上から編集frontierの再利用を採用する。探索戦略の変更によるRF精度向上、共同ML全推定の一般的な速度優位、",
              "1000種10000配列での全ML収束はこの結果から主張しない。\n",
              "[機械可読evidence](validation/tree-search-20261025.json)。初回の測定ヘルパーは依存inventoryの段階で失敗し、",
              "タイミング行は0件。元のcompile receiptと失敗記録を保持し、ライブラリ隣の実行ファイルへ配置を直して測定した。\n"]
    lines += ["続く最初の120行は96 success / 24 failed。1サイト条件2件に全欠損tipが混ざり、両版とも入力検証で拒否した。",
              "全120行・入力生成コード・バイナリを保存し、1サイトのalphabetだけをACGTに制限して全10条件を再実行した。",
              "採用基準、条件数、入力サイズ、実行順、反復数は変えていない。最終表の120行とは別の試行として保持する。\n"]
    if any("collision" in entry["report_source"] for entry in verification.values()):
        lines += ["初回driverの監査reportとコマンドreceiptが同名だったため、監査の成功・件数は保存済みのJSON stdoutから収録した。",
                  "元receipt/stdoutを保全し、再現用driverのファイル名を分離した。推定・採点・監査判定の結果は変更していない。\n"]
    doc = ROOT / "docs/tree_search_20261025.md"
    original = doc.read_text()
    assert "## 実測結果と採用判断" not in original
    doc.write_text(original + "\n".join(lines))
    for path, text in (
        (ROOT / "docs/implementation_status.md", "\n\n### 2026-10-25: certified sequence candidate frontiers\n\n"
         "RAxML-NG/IQ-TREE/GeneRax search research led to reuse of native candidate edit frontiers in sequence preparation. "
         "Candidate coverage, full joint scoring, refinement, acceptance, and evaluation budgets are preserved. "
         "Release native56/56, development reference13/13, and macOS Debug ASan/UBSan56/56 pass; "
         "installed no-PATH contracts and the original bundle hashes pass. "
         "The registered repeated kernel/native-search measurements pass the exact-output and performance gates. "
         "Both versions refresh the complete standing112-input20-family five-method comparison with fresh timings. "
         "See [research, measurements and limits](tree_search_20261025.md) and "
         "[evidence](validation/tree-search-20261025.json). No general joint-inference speed or accuracy gain, Linux/LSan result, "
         "or maximum-scale convergence is implied.\n"),
        (ROOT / "docs/five_method_comparison.md", "\n\n## 2026-10-25: candidate-frontier sequence preparation\n\n"
         f"Actual new binary `{delivery['native']['executable_sha256']}` ({delivery['version']}). "
         f"Standing{panels['candidate']['datasets']} inputs/{panels['candidate']['families']} independent families; "
         f"all-five common outputs{panels['candidate']['common_pairs']}, all-five-success{panels['candidate']['complete_pairs']}. "
         "Fresh measurements for all methods; reused/imported0. Same60-second wall ceilings, aioi500000 evaluations, "
         "one repetition, CPU1worker. Equal ceilings do not imply equal consumed time or evaluation work.\n\n" +
         "\n".join(table) + "\n\nFamily-balanced common-output means; all statuses and denominators, baseline comparison, "
         "exact-output/SciPy/fixed-state audits and timing limits are in [the study](tree_search_20261025.md) and "
         "[evidence](validation/tree-search-20261025.json). Single-repetition full-inference times are descriptive.\n")):
        with path.open("a") as output:
            output.write(text)


if __name__ == "__main__":
    main()
