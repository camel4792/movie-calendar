"""Copies the Claude artifact into this site: python3 sync.py artifact.html
Writes movies.txt (the film list) and index.html (same page, plus TMDB posters,
minus the parts that only work inside Claude). If the page code changed so much
that an edit no longer fits, index.html is left alone and only movies.txt and
the "checked" date are updated."""
import re,sys
s=open(sys.argv[1],encoding='utf-8').read()
s=s[s.index('<title>'):]
if s.rstrip().endswith('</body></html>'):s=s.rstrip()[:-len('</body></html>')]
A='<script id="data" type="text/plain">\n'
a,r=s.split(A);d,b=r.split('</script>',1)
rows=[l.split('|') for l in d.strip().split('\n')]
assert len(rows)>=100,'film list looks too short'
for f in rows:
    assert 9<=len(f)<=12 and re.fullmatch(r'\d{4}-\d\d-\d\d',f[0]) and '<' not in ''.join(f),f
open('movies.txt','w',encoding='utf-8').write(d.strip()+'\n')
def page():
    global a,b
    def R(t,x,y):
        assert t.count(x)==1,(t.count(x),x[:60]);return t.replace(x,y)
    a=re.sub(r'<meta name="claude:[^>]*>\n','',a)
    head,body=a.split('</style>',1)
    head+='''.pic{position:relative;overflow:hidden;display:block;flex:none}.pic img{width:100%;height:100%;object-fit:cover;display:block}
.open>.pic,.open>svg{flex:0 0 68px!important;width:68px;height:102px;border-radius:6px}.open>span:last-child{flex:1}#now button>svg{height:207px}#now .pic{width:138px;height:207px;border-radius:8px;box-shadow:0 6px 0 #0003}
.art.has{height:min(380px,48dvh)}.art .pic{height:100%}.art .pic img{object-fit:contain}
</style>'''
    b=R(b,'function art(m,wide){','''let P0={};
function art(m,wide){const p=P0[m.id];return p?`<span class="pic" data-i="${m.i}" data-w="${wide?1:''}" style="background:${G[m.g[0]][1]}"><img loading="lazy" alt="" src="https://image.tmdb.org/t/p/${wide?'w500':'w342'}${E(p)}"></span>`:draw0(m,wide)}
function draw0(m,wide){''')
    b=R(b,"const M=$('#data').textContent.trim()","const [txt,pj]=await Promise.all([fetch('movies.txt',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.text()}),fetch('posters.json',{cache:'no-cache'}).then(r=>r.json()).catch(()=>({}))]);\nconst M=txt.trim()")
    b=R(b,'function draw0','function draw0') 
    b=R(b,"let P0={};","let P0=pj;")
    b=R(b,'<div class="art">${art(m,1)}','<div class="art ${P0[m.id]?\'has\':\'\'}">${art(m,1)}')
    b=re.sub(r"\(async\(\)=>\{try\{const \[db,user\].*?\}\)\(\);\n","document.addEventListener('error',e=>{const p=e.target.closest?.('.pic');if(p)p.outerHTML=draw0(M[p.dataset.i],p.dataset.w)},true);\n",b,flags=re.S)
    assert 'claude.use' not in b
    i=b.index('<script>\n{');b=b[:i]+'<script type="module">\ntry{'+b[i+len('<script>\n{'):]
    j=b.rindex('}\n</script>');b=b[:j]+"}catch(e){console.error(e);document.querySelector('#list').innerHTML='<p class=\"empty\">The movie list did not load. Please refresh.</p>'}\n</script>"+b[j+len('}\n</script>'):]
    foot='<p>Posters from <a href="https://www.themoviedb.org/">TMDB</a>. This product uses the TMDB API but is not endorsed or certified by TMDB. Films without a poster show an original drawing. Saved films stay in this browser only.</p></div></footer>'
    body=R(body,'</div></footer>',foot);body=body.replace(' Tile art is illustrative, not the official posters.','')
    open('index.html','w').write('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><link rel="icon" type="image/png" href="icons/favicon.png"><link rel="apple-touch-icon" href="icons/apple-touch-icon.png"><link rel="manifest" href="manifest.webmanifest"><meta name="apple-mobile-web-app-title" content="Movies"><meta name="theme-color" content="#8f0c20">\n'+head.replace('<style>\n','<style>\nbody{margin:0}[hidden]{display:none!important}\n',1)+'</head><body>'+body+b.strip()+'\n</body></html>\n')


try:
    page();print('page and film list synced')
except (AssertionError,ValueError) as e:
    m=re.search(r'Dates and scores checked [^.]*\.',s)
    t=open('index.html',encoding='utf-8').read()
    if m:t=re.sub(r'Dates and scores checked [^.]*\.',m[0],t)
    open('index.html','w',encoding='utf-8').write(t);print('film list synced; PAGE CODE NOT SYNCED:',e)
