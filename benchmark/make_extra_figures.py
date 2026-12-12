"""Figure: classification of the stable benchmark disagreements by cause."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

plt.rcParams.update({'font.family': 'DejaVu Sans', 'savefig.dpi': 300, 'figure.dpi': 300})
C1='#2c5f8a'; C3='#a8c4dd'; CB='#444444'

# ---- Failure taxonomy of stable disagreements ----
fa = list(csv.DictReader(open('failure_analysis.csv')))
cats = ['operational','matrix','scope']
classes = ['groundwater','void','archaeology']
catcol = {'operational':'#3a7d44','matrix':'#d9a441','scope':'#b5443a'}
counts = {cl:{c:0 for c in cats} for cl in classes}
for r in fa:
    counts[r['target_class']][r['category']] += 1

fig, ax = plt.subplots(figsize=(6.6, 3.8))
x = np.arange(len(classes)); bottom = np.zeros(len(classes))
for c in cats:
    vals = [counts[cl][c] for cl in classes]
    ax.bar(x, vals, bottom=bottom, color=catcol[c], label=c, width=0.6, edgecolor='white', linewidth=0.6)
    for i,(v,b0) in enumerate(zip(vals,bottom)):
        if v>0:
            ax.text(i, b0+v/2, str(v), ha='center', va='center', color='white', fontsize=9, fontweight='bold')
    bottom += vals
ax.set_xticks(x); ax.set_xticklabels([c.capitalize() for c in classes], fontsize=9)
ax.set_ylabel('Number of stable mismatches')
ax.set_title(f'Classification of stable top-1 mismatches (n={len(fa)})', fontsize=10, loc='left')
lab = {'operational':'Operational (deployed method rank 2; logistical choice)',
       'matrix':'Matrix/resolution (ERT-GPR dominance; shortlist retained)',
       'scope':'Scope (diagnostic basis weakly represented; out of top-3)'}
handles = [mpatches.Patch(color=catcol[c], label=lab[c]) for c in cats]
ax.legend(handles=handles, frameon=False, fontsize=7.6, loc='upper right')
ax.grid(axis='y', alpha=0.25, lw=0.5); ax.set_axisbelow(True)
ax.set_ylim(0, 7)
fig.tight_layout()
fig.savefig('Fig_failure_taxonomy.png', bbox_inches='tight')
plt.close(fig)
print("wrote Fig_failure_taxonomy.png")
