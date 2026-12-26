"""Checks the data files, then builds the Claude version of the page from this
site: python3 build_artifact.py out.html
This repository is the only original. The Claude version is the same page with
the data built in, saved films kept in the viewer's Claude account, drawings in
place of posters (outside images are blocked there) and no pull to refresh.
A failed check or an edit that no longer fits stops the script."""
import json,re,subprocess,sys
rd=lambda p:open(p,encoding='utf-8').read()
s,txt,loc=rd('index.html'),rd('movies.txt').strip(),rd('theaters.json')
D=r'\d{4}-\d\d-\d\d'
G='Action Superhero Sci-fi Fantasy Horror Thriller Comedy Romance Drama Animation'.split()
rows=[l.split('|') for l in txt.split('\n')]
assert len(rows)>=100,'film list looks too short'
for f in rows:
    assert 9<=len(f)<=12 and re.fullmatch(D,f[0]) and '<' not in ''.join(f) and set(f[2].split(','))<=set(G),f
    assert all(not v or (v.isdigit() and int(v)<=100) for v in (f+['']*3)[7:9]+(f+['']*3)[10:11]),f
    assert re.fullmatch(r'W|L|\d*',(f+['']*3)[11]),f
assert [f[0] for f in rows]==sorted(f[0] for f in rows),'films must be in date order'
known={f[1] for f in rows};assert len(known)==len(rows),'duplicate title'
L=json.loads(loc)
for l in L['films']:
    f=l.split('|');assert len(f)==7 and re.fullmatch(r'(\d{4})?',f[0]) and set(f[2].split(','))<=set(G) and '<' not in l,l
    known.add(f[1])
assert re.fullmatch(D,L['checked']) and len(L['theaters'])==3
for t in L['theaters']:
    assert t['url'].startswith('https://')
    for x in t['now']:assert x['t'] in known and all(re.fullmatch(D,k) for k in x['times']),x
    for x in t['soon']:assert x['t'] in known and re.fullmatch(D,x['d']),x

# The site's publish step leaves the streaming list on the "data" branch. Logos are outside images, so only names go in.
subprocess.run(['git','fetch','-q','origin','data'],capture_output=True)
g=subprocess.run(['git','show','FETCH_HEAD:streaming.json'],capture_output=True,text=True)
if g.returncode:print('NOTE: no streaming list found; built without it')
home={k:{'u':v['u'],'s':[[n,''] for n,_ in v['s']],'r':[[n,''] for n,_ in v['r']]} for k,v in (json.loads(g.stdout) if not g.returncode else {}).items()}

g=subprocess.run(['git','show','FETCH_HEAD:runtimes.json'],capture_output=True,text=True)
lens=json.loads(g.stdout) if not g.returncode else {}

b=L['box'];assert re.fullmatch(D,b['friday']) and 1<=len(b['films'])<=10
for t,g in b['films']:assert t in known and g>0,t
assert [g for _,g in b['films']]==sorted((g for _,g in b['films']),reverse=True),'box office must be highest first'

def sub(a,b,flags=re.S):
    global s
    s,n=re.subn(a,lambda m:b,s,flags=flags);assert n==1,(n,a)
title=re.search(r'<title>.*?</title>',s)[0]
font=re.search(r'<link rel="stylesheet"[^>]*fonts\.googleapis[^>]*>',s)[0]
style=re.search(r'<style>.*?</style>',s,re.S)[0]
s=s[s.index('<body>')+6:s.rindex('</body>')].strip()
sub(r'<div id="ptr".*?</div><div id="page"><script>.*?</script>','<div id="page">')
sub(r"const get=async mode=>.*?(?=function use)","")
sub(r"use\(await get\('no-cache'\)\)","use([$('#data').textContent,{},JSON.parse($('#theaters').textContent),JSON.parse($('#home').textContent),JSON.parse($('#lens').textContent)])")
sub(r"// Phones can hold an old copy.*?(?=document\.addEventListener\('error')",'''(async()=>{try{const [db,user]=await Promise.all([claude.use('db'),claude.use('user')]);const id=await user?.id();if(!db||!id)return;
 col=db.collection('data/users/'+id);
 col.onSnapshot(s=>{if(s.metadata?.fromCache)return;saved=new Set(s.docs.filter(d=>d.data().saved).map(d=>d.id));mine=Object.fromEntries(s.docs.filter(d=>d.data().rating).map(d=>[d.id,d.data().rating]));keep();sync()},()=>{})}catch{}})();
''')
sub(r'<p>Posters and service logos from .*?</p>','<p>Tile art is illustrative. Streaming from <a href="https://www.justwatch.com/">JustWatch</a>, via TMDB.</p>')
sub(r'<script type="module">','<script id="data" type="text/plain">\n'+txt+'\n</script>\n<script id="theaters" type="application/json">'+json.dumps(L,ensure_ascii=False).replace('<','\\u003c')+'</script>\n<script id="home" type="application/json">'+json.dumps(home,ensure_ascii=False).replace('<','\\u003c')+'</script>\n<script id="lens" type="application/json">'+json.dumps(lens)+'</script>\n<script type="module">')
assert 'BUILD' not in s and 'get(' not in s.replace('.get(','') and 'fetch(' not in s and 'reload(' not in s
meta='<meta name="claude:search" content="A phone-friendly movie calendar called Moving Pictures. See the top weekend box office, what is playing in theaters now, what is on at three New Orleans theaters, and releases through December 2027. See which streaming services have a film. Browse by date, genre or score, compare Tomatometer, Popcornmeter and Metascore, search titles and cast, tap a film for plot, running time, cast and director, save films, and rate the ones already out. Illustrated poster tiles under a projector beam on midnight blue. Also: upcoming movies list, film release schedule.">\n<meta name="claude:viewport-fit-sides" content="cover">'
open(sys.argv[1],'w',encoding='utf-8').write('\n'.join([title,meta,font,style,s])+'\n')
print(len(rows),'films and local listings OK; Claude version written')
