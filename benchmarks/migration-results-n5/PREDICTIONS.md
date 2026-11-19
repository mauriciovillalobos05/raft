# Preregistered N=5 predictions

Specification date: 2026-11-10. No N=5 trials have been run for this evaluation.
This file must be committed before running the N=5 campaign. The runner checks
that its bytes match HEAD and records the commit identifier in the manifest.

Full membership N=5, majority q=3. M is the mutually compatible, fully
communicating strict-hybrid set; f counts failures **inside M**.

| Arm | Initial configuration | Intervention | Surviving M | Prediction |
| --- | --- | --- | ---: | --- |
| A | ABCD strict hybrid; E classical | Kill the current strict leader | 3 | Initial commit and post-failure verified commit succeed |
| B | ABC strict hybrid; DE classical | Kill the current strict leader | 2 | Initial commit succeeds; no post-failure verified commit within the window |
| C | ABC strict hybrid; DE classical | Kill E, outside M | 3 | Initial commit and continued verified commits succeed; no new election is required |
| D | ABCD hybrid-preferred; E classical | Upgrade E to preferred; restart B,C,D,E,A into strict one at a time; kill the current leader twice sequentially | 3 after second kill | Progress/history checks after every restart and recovery after both kills |

Use ten or more randomized blocks, every arm once per block. Node-specific
fixed timeout draws are derived from campaign seed and block, shared across
arms and process restarts. Use the Task 1 pilot-selected setting; if 150–300 ms
is unstable, retain that pilot and use the explicitly documented conservative
setting for the primary N=5 evaluation. Observe every kill for at least three
times the configured maximum timeout. Keep failures and infrastructure errors.
Never summarize B's observation deadline as a measured gap or recovery mean.

The bound predicts quorum feasibility, conditional on communication, log
freshness, correct protocol implementation, and adequate observation time. It
is not a promise of a particular election latency. Preserve snapshots, timer
and election events, traffic failures and worker logs for disagreements; report
rather than erase discrepancies. No automatic retries or replacement trials.

A and B must kill a member of M; C must kill a classical node. D's first
recovery must be verified before the second leader is killed. Historical-value
checks follow every successful restart/failure phase.
