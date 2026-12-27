# T-014 · Q-029 local VLM runtime checkpoint

Scope: the three exact artifacts in ADR-012, synthetic local development only.
Q-029 was explicitly approved. No Python package, skill, lockfile, API or
application worker was changed for this checkpoint.

## Commands and observed result

| Command | Result |
|---|---|
| `python -m scripts.install_vlm_runtime` | Three exact byte/SHA pins installed; `installed.json` |
| `python -m scripts.prepare_vlm_runtime` | Static ZIP/PE checks and only CLI dependency extraction; `runtime-files.json` |
| `python -m scripts.probe_vlm_runtime` | version/help/devices each exit 0, including after VLM-only Job update |
| `python -m scripts.benchmark_vlm_synthetic` | First attempt resource failure; later admission refusal; most recent admitted attempt stopped at host physical RAM floor, no model output |
| `python -m scripts.check_chart_ocr_grounding` | Bounded approved OCR on exact synthetic PNG; three printed numbers found, label C absent |
| scoped `ruff check`, `black --check`, `pip check`, `vibe.py skills audit`, `plan.py check` | Exit 0; framework/dependency checks do not verify visual model quality |
| `python -m unittest tests.unit.test_vlm_benchmark -v` (27/12) | 2 synthetic harness tests pass after RED: score only current run and retain separate rejected admissions; no model executed |
| `python -m unittest tests.unit.test_vlm_benchmark -v` (next checkpoint) | 3 tests pass; new RED had 3 subcase failures where title/unit/uncertainty was wrong but numeric bars were exact; no model executed |

## Evidence

- `installed.json` records the approved byte counts and SHA-256 of llama.cpp
  b13718 Windows Vulkan, Qwen3-VL-2B Q4_K_M and its F16 projector. The installer
  verifies before installing and refuses to replace conflicting files.
- `zip-inspection.json` checks names and expansion size before extraction.
  `runtime-files.json` records the exact 23 extracted CLI/runtime files and
  hashes; server/RPC executables were not extracted.
- Bounded CLI probes returned exit 0 for `--version`, `--help` and
  `--list-devices`. The binary reports build 13718, commit 5595b906d.
  Device enumeration found NVIDIA Vulkan1 and AMD Vulkan0; the benchmark
  selected the NVIDIA device explicitly.
- A synthetic 448×320 chart and JSON schema were generated locally. The first
  inference attempt failed before generation: Vulkan reported it could not
  allocate a 1,072,890,880-byte buffer while the probe's 1 GiB Job commit was
  nearly full. That command output was observed, but its raw log was overwritten
  by the next attempt under the same label; do not treat the current
  `chart-smoke-stderr.txt` as evidence for this first error. The harness now
  assigns a unique label per future run and writes a per-run report.
- The already approved Vietnamese OCR ran on that exact synthetic PNG in the
  application's bounded parser child (`chart-ocr.json`). It found printed
  numbers 40/65/25, title/unit and labels A/B, but missed label C. The output
  is incomplete grounding evidence, so numeric presence alone cannot approve
  a chart fact or infer label-to-value relationships.
- A revised VLM-only Job cap of 2 GiB, 90 CPU seconds and a 256 MiB physical /
  1 GiB commit free floor was prepared. It leaves the application's parser
  limit unchanged. Under the revised Job, `--version`, `--help`, and
  `--list-devices` each returned exit 0. The next admission check **rejected**
  inference because free system commit was only 1,330,712,576 bytes. Its
  `admission.json` was subsequently overwritten, so this remains a command
  observation rather than retained raw evidence. A later admission with 745,979,904 bytes of free physical
  RAM and 4,586,786,816 free commit allowed a second synthetic attempt, but
  the monitor stopped it at the 256 MiB physical RAM floor before output
  (`chart-benchmark.json`); peak Job commit was only 194,023,424 bytes at that
  point. This is a controlled stop, not successful inference. After that
  observation, the next-run admission minimum was raised to 1 GiB free physical
  RAM and 3 GiB free commit; no third model execution has occurred. The approved
  artifacts remain pinned.
- Benchmark bookkeeping was corrected after two RED tests: a uniquely labeled
  model run wrote `<label>-stdout.txt`, but scoring read the old fixed
  `chart-smoke-stdout.txt`. The fixed file could falsely fail or pass a new
  attempt. Scoring now reads the same label used by `run()`. Rejected and
  admitted resource records use `<label>-admission.json`; a new benchmark
  report uses only `<label>-benchmark.json`. Existing fixed-name historical
  files are retained as historical evidence, not updated. The RED and GREEN
  logs are `benchmark-bookkeeping-red.log` and
  `benchmark-bookkeeping-green.log`; tests use a disposable directory and
  fake model output, so they prove harness association only.
- The real post-fix `python -m scripts.benchmark_vlm_synthetic` verified pinned
  model bytes, then exited 1 at admission without launching inference.
  `chart-smoke-1798350434168316600-admission.json` records 685,068,288 free
  physical bytes, 10,795,229,184 free commit bytes and 3,977 MiB free VRAM.
  No stdout/stderr/result for that run exists because `run()` was not called.
  The 1 GiB physical admission threshold remains in force.
- A second harness RED showed a false pass when the three bar numbers matched
  but the chart title, unit, or uncertainty list was wrong. The benchmark
  recorded `title_exact` and `unit_exact` but did not require them for exit 0;
  it did not inspect `uncertainties`. The scored synthetic chart now requires
  exact numbers, title, unit and an empty uncertainty list. Three test methods
  are GREEN, including all three wrong-field subcases;
  `benchmark-grounding-red.log` and `benchmark-grounding-green.log` retain the
  RED/GREEN output. These are fake CLI outputs, not VLM accuracy evidence.
  Current code ran the real admission again: exit 1 with no inference;
  `chart-smoke-1798350720149776100-admission.json` records 580,444,160 free
  physical bytes, 10,670,567,424 free commit bytes and 3,977 MiB free VRAM.

## Limits and next step

The CLI probe is a Windows Job, bounded output and `--offline` invocation, not
an OS network/filesystem sandbox. Upstream advisories and model card were
reviewed; license/security review is not cleared for production or real data.
Only a synthetic chart was attempted. No parseable VLM output, grounding,
latency distribution or accuracy result exists yet. Re-run the same admitted
benchmark when memory/commit is available, then evaluate grounding and decide
how to integrate a bounded region adapter. Do not swap models or use an external
provider from this failure. T-014 stays draft while its T-013 dependency remains
open; this is independent preparation, not acceptance of its visual pipeline.
The Master remains open.

Current scope fingerprints: `scripts/benchmark_vlm_synthetic.py`
SHA-256 `867452cd1057faabe33f8f30901b76c1d48e7d0ab573aa1b275f925681f602d4`;
`tests/unit/test_vlm_benchmark.py`
SHA-256 `7899a3f33541d95afb2cf6ee79d6dfc5de039bda708633382363cfe906ae87b3`.
This workspace has no Git metadata; these hashes cover only the listed files.
