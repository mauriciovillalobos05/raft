"""IEEE single-column figures from completed observations only.

Run export_evidence.py first, then: python plot_figures.py
Requires matplotlib. PDF and SVG outputs are vector; PNGs are DOCX previews.
No fabricated points, interpolation, outlier removal, or imputed detection times.
"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': 'serif', 'font.size': 7,
                     'axes.labelsize': 7, 'axes.titlesize': 7,
                     'xtick.labelsize': 6, 'ytick.labelsize': 6,
                     'pdf.fonttype': 42, 'ps.fonttype': 42,
                     'svg.fonttype': 'none', 'axes.spines.top': False,
                     'axes.spines.right': False})

def save(fig, name):
    # Fixed physical width 3.375 in; do not use bbox_inches='tight'.
    for ext in ('pdf', 'svg', 'png'):
        fig.savefig(HERE / f'{name}.{ext}', dpi=450, facecolor='white')
    plt.close(fig)

def recovery():
    with (HERE / 'completed_peer_trials.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 30
    fig, axes = plt.subplots(3, 1, figsize=(3.375, 4.45), sharex=True)
    for ax, condition, label in zip(axes, ('baseline', 'delay', 'stalls'),
                                    ('Relay baseline', '10 ms per chunk', 'Delay and seeded stalls')):
        subset = [r for r in rows if r['condition'] == condition]
        for mode, offset in [('fresh', 0), ('pooled', 6)]:
            for r in subset:
                if r['mode'] != mode:
                    continue
                y = int(r['trial']) + offset
                leader = float(r['failure_to_leader_ms']) / 1000
                commit = float(r['failure_to_verified_commit_ms']) / 1000
                ax.plot([0, commit], [y, y], color='0.65', lw=.6,
                        ls='-' if mode == 'fresh' else '--')
                ax.plot(leader, y, 'o', mfc='white', mec='black', ms=3, mew=.6)
                ax.plot(commit, y, 's', mfc='black', mec='black', ms=2.5)
        ax.set_title(label, loc='left', pad=3)
        ax.set_yticks([1, 3, 5, 7, 9, 11], ['F1', 'F3', 'F5', 'P1', 'P3', 'P5'])
        ax.set_ylim(11.7, .3)
        ax.grid(axis='x', color='0.9', lw=.4)
    # Set common limits after all panels: setting the first panel's bound early
    # would freeze shared-axis autoscaling and clip longer later observations.
    maximum = max(float(r['failure_to_verified_commit_ms']) / 1000 for r in rows)
    axes[-1].set_xlim(0, maximum * 1.05)
    axes[-1].set_xlabel('Seconds from leader termination request')
    fig.text(.17, .985, '○  First observed leader     ■  Verified commit', va='top', fontsize=7)
    fig.subplots_adjust(left=.15, right=.97, top=.91, bottom=.10, hspace=.48)
    save(fig, 'recovery_timeline')

def quorum():
    fig, ax = plt.subplots(figsize=(3.375, 2.35))
    ax.set(xlim=(0, 10), ylim=(0, 7)); ax.axis('off')
    for name, x, y in [('A', 5, 5.5), ('B', 2, 2.5), ('C', 8, 2.5)]:
        ax.add_patch(Circle((x, y), .46, facecolor='white', edgecolor='black', lw=.8))
        ax.text(x, y, name, ha='center', va='center', fontsize=9)
    for start, end in [((4.65, 5.15),(2.35,2.85)), ((5.35,5.15),(7.65,2.85))]:
        ax.add_patch(FancyArrowPatch(start,end,arrowstyle='<->',mutation_scale=7,lw=.7))
    ax.text(5,6.45,'A leads initially; then A stops',ha='center')
    ax.plot([4.5,5.5],[5,6],color='black',lw=1)
    ax.plot([4.5,5.5],[6,5],color='black',lw=1)
    ax.add_patch(Rectangle((4,2.05),2,.9,fill=False,lw=.7))
    ax.text(5,2.5,'TLS relay',ha='center',va='center')
    for start,end in [((2.5,2.5),(4,2.5)),((6,2.5),(7.5,2.5))]:
        ax.add_patch(FancyArrowPatch(start,end,arrowstyle='<->',mutation_scale=7,lw=.8))
    ax.text(5,1.25,'B–C must carry votes and replication',ha='center')
    ax.text(5,.35,'N = 3, q = 2; compatible survivors ≥ q',ha='center')
    fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.98)
    save(fig,'quorum_transport')

if __name__ == '__main__':
    quorum()
    recovery()
