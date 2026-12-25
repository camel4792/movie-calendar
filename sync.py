"""Copies the film list from the Claude artifact: python3 sync.py artifact.html
Writes movies.txt and updates the "checked" date in index.html. The page itself
is edited in this repository, not copied. theaters.json (local listings) is
maintained here too; this script checks its shape."""
import json,re,sys
s=open(sys.argv[1],encoding='utf-8').read()
d=s.split('<script id="data" type="text/plain">\n')[1].split('</script>',1)[0]
rows=[l.split('|') for l in d.strip().split('\n')]
assert len(rows)>=100,'film list looks too short'
for f in rows:
    assert 9<=len(f)<=12 and re.fullmatch(r'\d{4}-\d\d-\d\d',f[0]) and '<' not in ''.join(f),f
open('movies.txt','w',encoding='utf-8').write(d.strip()+'\n')
m=re.search(r'Dates and scores checked [^.]*\.',s)
t=open('index.html',encoding='utf-8').read()
if m:open('index.html','w',encoding='utf-8').write(re.sub(r'Dates and scores checked [^.]*\.',m[0],t))
L=json.load(open('theaters.json',encoding='utf-8'));D=r'\d{4}-\d\d-\d\d'
G='Action Superhero Sci-fi Fantasy Horror Thriller Comedy Romance Drama Animation'.split()
known={f[1] for f in rows}
for l in L['films']:
    f=l.split('|');assert len(f)==7 and re.fullmatch(r'(\d{4})?',f[0]) and set(f[2].split(','))<=set(G) and '<' not in l,l
    known.add(f[1])
assert re.fullmatch(D,L['checked']) and len(L['theaters'])==3
for t in L['theaters']:
    assert t['url'].startswith('https://')
    for x in t['now']:assert x['t'] in known and all(re.fullmatch(D,k) for k in x['times']),x
    for x in t['soon']:assert x['t'] in known and re.fullmatch(D,x['d']),x
print(len(rows),'films synced; local listings OK')
