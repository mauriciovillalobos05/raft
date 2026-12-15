# Manuscript revision evidence audit

Revision date: November 12, 2026. Only completed experiments are presented as empirical results. The retained template and original manuscript remain unchanged; the revised paper is a separate file.

## Included evidence

| Evidence | Completed scope | Manuscript use |
| --- | --- | --- |
| `benchmarks/revised-results/REPORT.md`, `CONFIDENCE_INTERVALS.md`, `raw.csv`, `handshakes.csv`, manifest | 15 trials per profile, randomized profile/concurrency order | Current cost baseline and paired intervals |
| `benchmarks/results/REPORT.md` | Earlier 5-trial baseline | Baseline-to-baseline drift, not pooled with the rerun |
| `benchmarks/scenario-results/REPORT.md` and per-trial JSON | Three client-link trials; three quorum configurations with three trials each | Descriptive client results and controlled quorum outcomes |
| `benchmarks/migration-results/REPORT.md`, manifest and per-trial JSON | Five blocks, two rollout strategies and six peer arms | Completed rollout and automatic-recovery results |
| `benchmarks/test-results/REPORT.md` | Historical security matrix | Explicitly retained verification, not a new execution |

## Requested checks against implementation

- Completed recovery uses native randomized 5–10 second election timers and a 100 ms wait after each completed replication round. The completed baseline/client experiments use a 10 ms replication wait. These waits are not guaranteed heartbeat periods.
- Completed recovery does **not** establish shared timeout draws across arms. Its randomized schedule seed is not represented as shared per-node election randomness.
- The current baseline has 15 trials per profile. The completed peer study has five per arm, not fifteen. Client experiments have three trials, fixed condition/mode order, and no confidence intervals.
- N=5 arms A–D are implemented/specifiable, but the repository records no executed N=5 trial. The prediction file is not committed. Neither preregistration nor observed-versus-predicted N=5 agreement is claimed.
- `RESULTS_SUMMARY.md` and the `evaluation-blocked-*` summaries describe blocked attempts, not completed experiments. Their `trials.csv` files have only a `status` header. No points or estimates are taken from them.

## Applied corrections

- Research questions and contributions now cover cost, rollout/quorum availability, and peer transport's election/commit recovery effects. N=5 appears only as an explicitly analytical consequence of the membership bound and future validation.
- The abstract omits the transaction total, uses traceable paired intervals, and distinguishes election-call execution from total recovery. Two versions are supplied in `ABSTRACT_VERSIONS.md`.
- The early-strict whole-sequence gap mean/CI is removed. Its result is 0/5 recovered within twelve seconds, followed by compatibility repair. The whole-sequence statistic mixes the intentional outage and repair and is not recovery under unchanged policy.
- No per-phase gap values are invented. The completed older campaign retains stage request percentiles and restart timestamps, not the later campaign's validated per-intervention gap export. The paper does not relabel request latency as a commit gap.
- Controlled quorum wording is “three configurations, three trials each (deterministic outcomes).”
- Five merged tables replace the earlier eight-table plan. Two figures are included.
- Cost conclusions are limited to the local 10 ms-wait workload. General enterprise affordability is not claimed.
- CPU chip, physical-core count, RAM and controlled background load are not recorded for the completed campaigns. Metadata from later blocked probes is not retroactively assigned to those experiments.
- Client handshake medians do not exactly agree: the completed client study reports 2.673/2.900 ms, versus 2.611/2.861 ms in the randomized baseline. Wording reports their proximity and differing sampling context without suggesting a different cryptographic mechanism.

## Figure provenance and reproduction

`revision_sources/export_evidence.py` exports all thirty completed peer trials, unchanged, from their original JSON into `figures/completed_peer_trials.csv`. `source_hashes.json` records each source SHA-256. This is a new documentary export of old observations, not a new experiment or the blocked rerun. `figures/plot_figures.py` reads that CSV and plots all points. The plot shows first observed leader and verified commit, not an unavailable detection timestamp or an invented additive decomposition.

Both figures have a physical width of 3.375 inches, grayscale-safe marks and vector PDF/SVG outputs. PNG versions are embedded for reliable DOCX rendering. Run with Python and Matplotlib:

```sh
python manuscript_output/revision_sources/export_evidence.py
python manuscript_output/figures/plot_figures.py
python manuscript_output/revision_sources/build_manuscript.py
```

No benchmark or security tests were rerun for this editorial revision. No missing-value placeholders are included, as requested.

## Final verification

All six rendered pages were visually inspected. Five tables and two figures are present. Every manuscript source paragraph was checked for complete transfer; all thirty exported recovery rows match the source JSON numerically. The delayed-link paired means recompute to −323.58 ms for election-call execution and 792.70 ms for total recovery. All template package parts other than the body, image relationships, and image content types remain byte-identical. The retained reference SHA-256 is cb8ff3aebc886321c7836a33dc1daad21958b33eec474d3579f50e24f85ab551.
