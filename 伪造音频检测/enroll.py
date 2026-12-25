from pathlib import Path as P
r=P('D:/RawNetData/LA')
for s in ['dev','eval']:
 a={x for f in r.glob('*asv_protocols/*'+s+'*.trn.txt') for l in f.read_text().splitlines() for x in l.split()[1].split(',')}
 b={p.stem for p in (r/('ASVspoof2019_LA_'+s)/'flac').glob('*_A*.flac')}
 print(s,len(a),len(b),len(a^b))
