# Preregistered N=5 predictions

Original specification: 2026-11-10. Timer protocol revision v2 follows the
2026-11-19 v1 smoke and pilot. The v1 N=5 arm-C smoke succeeded; neither
three-node pilot setting qualified. This revision has no live results yet.
The quorum predictions below are unchanged; the timer methodology is revised.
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
timeout draws use SHA-256 of `raft-timer-v2:{seed}:{block}:{node}:{term}`,
where term is the current Raft term. Draws remain fixed within a term and change
on election retries as terms advance. They are shared across arms/restarts at
the same term, without dependence on heartbeat reset counts. Different term
histories need not use the same realized draws. Retain the v1 pilot as prior
evidence; rerun the full v2 pilot and select only a setting that qualifies.
If neither qualifies, investigate instead of launching the primary campaign. Observe every kill for at least three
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
