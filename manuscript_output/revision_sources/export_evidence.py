"""Export completed recovery observations verbatim; never use blocked rerun CSVs."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'manuscript_output/figures'

def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    provenance = []
    for path in sorted((ROOT / 'benchmarks/migration-results').glob('peer-*.json')):
        data = json.loads(path.read_text())
        assert data['passed'] and data['failure']['recovered']
        row = {k: data[k] for k in ('trial', 'condition', 'mode')}
        row.update({k: data['failure'][k] for k in
                    ('failure_to_leader_ms', 'failure_to_verified_commit_ms', 'election_execution_ms')})
        row['source'] = str(path.relative_to(ROOT))
        rows.append(row)
        provenance.append({'path': row['source'], 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    assert len(rows) == 30
    with (OUT / 'completed_peer_trials.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUT / 'source_hashes.json').write_text(json.dumps(provenance, indent=2) + '\n')

if __name__ == '__main__':
    main()
