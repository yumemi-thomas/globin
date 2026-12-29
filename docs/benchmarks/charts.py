"""Rebuild the README charts from the recorded native syntax runs."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import geometric_mean, median

root = Path(__file__).parent
samples = defaultdict(list)
hashes = {}
engines = ['Globin', 'Yuku', 'Oxc']
with (root / 'trials.csv').open() as f:
    for row in csv.DictReader(f):
        name = row['file']
        hashes[name] = row['sha256']
        samples[name, row['engine']].append(int(row['wall_ns']) / int(row['iterations']) / 1e6)

assert len(hashes) == 9 and len(set(hashes.values())) == 8
assert all(len(v) == 9 for v in samples.values())
ms = {k: median(v) for k, v in samples.items()}


def throughput(engine):
    ratios = defaultdict(list)
    for name, digest in hashes.items():
        ratios[digest].append(ms[name, 'Oxc'] / ms[name, engine])
    return geometric_mean(geometric_mean(v) for v in ratios.values())


def chart(filename, title, caption, values, unit):
    colors = ['#be3451', '#217b80', '#5265a5']
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 238" role="img">',
        f'<title>{title} — {caption}</title>',
        '<rect width="520" height="238" rx="14" fill="#f5f7fa"/>',
        '<g font-family="Arial, sans-serif" fill="#182335">',
        f'<text x="20" y="35" font-size="22" font-weight="bold">{title}</text>',
        f'<text x="20" y="60" font-size="16" fill="#49596c">{caption}</text>',
    ]
    for i, (engine, value, color) in enumerate(zip(engines, values, colors)):
        y = 83 + 50 * i
        width = 300 * value / max(values)
        svg.extend([
            f'<text x="20" y="{y+21}" font-size="18">{engine}</text>',
            f'<rect x="91" y="{y}" width="{width:.2f}" height="28" rx="4" fill="{color}"/>',
            f'<text x="498" y="{y+21}" text-anchor="end" font-size="18" font-weight="bold">{value:.2f}{unit}</text>',
        ])
    (root / filename).write_text('\n'.join(svg + ['</g>', '</svg>', '']))


rates = list(map(throughput, engines))
chart('throughput.svg', 'Relative throughput', '8 unique files · Oxc = 1× · Higher is faster', rates, '×')
chart('latency.svg', 'Time to parse typescript.js', '8.21 MB · Lower is faster',
      [ms['typescript.js', e] for e in engines], ' ms')
print(f'Globin vs Oxc {rates[0]:.3f}×, vs Yuku {rates[0]/rates[1]:.3f}×')
for name in sorted(hashes):
    print('|', name, '|', ' | '.join(f'{ms[name, e]:.5f}' for e in engines), '|')


def edit_chart():
    times = defaultdict(dict)
    with (root / 'edits.csv').open() as f:
        for row in csv.DictReader(f):
            key = row['workload'], row['strategy']
            times[key][int(row['block'])] = int(row['wall_ns']) / int(row['cycles']) / 1e6

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 306" role="img">',
        '<title>Globin wall time per 574 updates, including fallbacks</title>',
        '<rect width="680" height="306" rx="14" fill="#f5f7fa"/>',
        '<g font-family="Arial, sans-serif" fill="#182335">',
        '<text x="22" y="34" font-size="22" font-weight="bold">Time for 574 updates</text>',
        '<text x="22" y="59" font-size="16" fill="#49596c">287 edits and their undos · Includes full fallbacks · Lower is faster</text>',
    ]
    scale = 413 / max(median(v.values()) for v in times.values())
    for i, (mode, label) in enumerate([('parse', 'Build the tree'), ('read', 'Build and read every node and value')]):
        y = 91 + 110 * i
        full, inc = times[mode, 'full'], times[mode, 'incremental']
        assert full.keys() == inc.keys() == set(range(1, 12))
        ratio = median(full[b] / inc[b] for b in full)
        svg.append(f'<text x="22" y="{y}" font-size="18" font-weight="bold">{label}</text>')
        print(f'{mode}: {ratio:.3f}×')
        for j, (name, series, color) in enumerate([
            ('Incremental', inc, '#be3451'), ('Full reparse', full, '#5265a5')
        ]):
            ms = median(series.values())
            top = y + 12 + 32 * j
            svg.extend([
                f'<text x="22" y="{top+18}" font-size="17">{name}</text>',
                f'<rect x="134" y="{top}" width="{ms*scale:.2f}" height="24" rx="4" fill="{color}"/>',
                f'<text x="654" y="{top+18}" text-anchor="end" font-size="17" font-weight="bold">{ms:.2f} ms</text>',
            ])
    (root / 'edits.svg').write_text('\n'.join(svg + ['</g>', '</svg>', '']))


edit_chart()
