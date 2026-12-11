# Usage: python build.py <export.xls>  -> writes data.json and injects it into occupancy.html
import sys, json, re, datetime, xlrd, pathlib
here = pathlib.Path(__file__).parent
b = xlrd.open_workbook(sys.argv[1]); s = b.sheet_by_index(0)
rows = [s.row_values(r) for r in range(s.nrows)]
hdr = next(i for i, r in enumerate(rows) if len(r) > 2 and r[1] == 'Occ')
names = rows[hdr - 1]
cols = [(c, names[c]) for c in range(1, len(names), 2) if names[c] and names[c] != 'Total']
dates, occ = [], {n: [] for _, n in cols}
for r in rows[hdr + 1:]:
    if r[0] == 'Total': break
    if not r[0]: continue
    dates.append(str(r[0])[:10])
    for c, n in cols: occ[n].append(int(r[c]))
gen = next((str(x) for r in rows[:3] for x in r if re.search(r'\d{4}\s+\d', str(x))), '')
try: asof = datetime.datetime.strptime(gen, '%d %B %Y %I:%M%p').date().isoformat()
except Exception: asof = datetime.date.today().isoformat()
data = {'asOf': asof, 'generated': gen, 'dates': dates,
        'units': [{'name': n, 'type': n.split()[0], 'unit': n.split()[-1], 'occ': occ[n]} for _, n in cols]}
(here / 'data.json').write_text(json.dumps(data), encoding='utf-8')
tpl = (here / 'template.html').read_text(encoding='utf-8')
(here / 'occupancy.html').write_text(tpl.replace('/*DATA*/null', json.dumps(data)), encoding='utf-8')
print(len(data['units']), 'units', dates[0], '->', dates[-1], 'asOf', asof)
