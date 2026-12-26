// Looks up each film on TMDB. Writes posters.json, and streaming.json with where released films can be watched at home in the US (JustWatch data), and runtimes.json with lengths in minutes.
import {readFile,writeFile} from 'node:fs/promises';
const key=(process.env.TMDB_KEY||'').trim(),out={},home={},len={},miss=[],today=new Date().toISOString().slice(0,10);
const slug=t=>t.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const plain=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.'’]/g,'');
const norm=t=>slug(plain(t)).replace(/^the-|-the-movie$/g,'').replace(/-and-/g,'-');
const alias={'Ready or Not 2: Here I Come':'Ready or Not: Here I Come','Star Wars: The Mandalorian and Grogu':'The Mandalorian and Grogu',"Ocean's Eleven prequel":"Ocean's Prequel",'TMNT: Mutant Mayhem sequel':'Teenage Mutant Ninja Turtles: Mutant Mayhem 2'};
const search=async q=>(await api('search/movie',{query:q})).results||[];
async function api(path,args={}){
  const u=new URL('https://api.themoviedb.org/3/'+path);for(const k in args)u.searchParams.set(k,args[k]);
  const h={accept:'application/json'};
  if(key.length>40)h.authorization='Bearer '+key;else u.searchParams.set('api_key',key);
  const r=await fetch(u,{headers:h});
  if(r.status===401)throw new Error('TMDB rejected the key');
  if(!r.ok)throw new Error('TMDB error '+r.status);
  return r.json();
}
// Storefronts inside other apps, and ad tiers, repeat the same service. Keep one of each, best known first.
const names={'Amazon Prime Video':'Prime Video','Amazon Video':'Prime Video','Disney Plus':'Disney+','Paramount Plus':'Paramount+','Paramount Plus Essential':'Paramount+','Paramount Plus Premium':'Paramount+','Paramount+ with Showtime':'Paramount+','Apple TV Plus':'Apple TV','Apple TV+':'Apple TV','Apple TV Store':'Apple TV','Max':'HBO Max','Peacock Premium':'Peacock','Peacock Premium Plus':'Peacock','AMC Plus':'AMC+','MGM Plus':'MGM+','fuboTV':'Fubo','Tubi TV':'Tubi','YouTube Free':'YouTube','Amazon Prime Video Free':'Prime Video','Google Play Movies':'Google Play','Fandango At Home':'Fandango at Home','Criterion Channel':'Criterion Channel','The Roku Channel':'Roku Channel'};
const first=['Netflix','Hulu','HBO Max','Disney+','Apple TV','Prime Video','Peacock','Paramount+'],live=['Fubo','Philo','Sling TV','YouTube TV','DIRECTV'],rank=n=>live.includes(n)?100:(first.indexOf(n)+1)||99;
const list=(...a)=>{const o=new Map;for(const p of a.flat().filter(Boolean)){const raw=p.provider_name.trim();if(/^JustWatch|MX Player/.test(raw)||/(amazon|apple tv|roku premium|roku) channel$/i.test(raw)&&raw!=='The Roku Channel')continue;
  const n=raw.replace(/ (standard |basic )?with ads$/i,''),k=names[n]||n;if(!o.has(k))o.set(k,[k,p.logo_path||'',p.display_priority??99])}
  return [...o.values()].sort((x,y)=>rank(x[0])-rank(y[0])||x[2]-y[2]).map(x=>x.slice(0,2))};
function watch(d){
  const us=d['watch/providers']?.results?.US;if(!us)return;
  const s=list(us.flatrate,us.free,us.ads),r=list(us.rent,us.buy);
  if(s.length||r.length)return{u:us.link||'',s,r};
}
if(!key){console.log('No TMDB_KEY secret yet: publishing with drawings.');await writeFile('streaming.json','{}');await writeFile('runtimes.json','{}')}
else for(const l of [...(await readFile('movies.txt','utf8')).trim().split('\n'),...JSON.parse(await readFile('theaters.json','utf8')).films]){
  // Local repertory films have only a year, or nothing, in place of a date.
  const [date,title]=l.split('|'),y=+date.slice(0,4),q=alias[title]||title;if(out[slug(title)])continue;
  if(title.startsWith('Untitled'))continue;
  try{
    const c=(await search(q)).filter(m=>m.poster_path&&(norm(m.title)===norm(q)||norm(m.original_title)===norm(q))&&(!y||!m.release_date||Math.abs(+m.release_date.slice(0,4)-y)<=1));
    c.sort((a,b)=>Math.abs(new Date(a.release_date||'2100')-new Date(date))-Math.abs(new Date(b.release_date||'2100')-new Date(date)));
    // Second try: a title that is a longer or shorter form of ours, opening within 60 days.
    if(!c[0]){const near=m=>m.poster_path&&m.release_date&&Math.abs(new Date(m.release_date)-new Date(date))<60*864e5;
      const n=norm(q),part=m=>{const k=norm(m.title);return k.length>4&&(n.startsWith(k+'-')||k.startsWith(n+'-'))};
      const more=[...await search(q),...(q.includes(':')?await search(q.split(':')[0]):[])].filter(m=>near(m)&&(part(m)||norm(m.title)===n));
      if(more[0]){c.push(more[0]);console.log('Close match: '+title+' -> '+more[0].title)}}
    if(c[0]){out[slug(title)]=c[0].poster_path;try{const d=await api('movie/'+c[0].id,{append_to_response:'watch/providers'});if(d.runtime>=40)len[slug(title)]=d.runtime;const w=!date||date<=today?watch(d):null;if(w)home[slug(title)]=w}catch(e){console.log('No details: '+title+' ('+e.message+')')}}else miss.push(title);
  }catch(e){if(/key/.test(e.message))throw e;miss.push(title+' ('+e.message+')')}
  await new Promise(r=>setTimeout(r,60));
}
await writeFile('posters.json',JSON.stringify(out));await writeFile('streaming.json',JSON.stringify(home));await writeFile('runtimes.json',JSON.stringify(len));
console.log(Object.keys(len).length+' running times');
console.log(Object.keys(home).length+' films to watch at home');
console.log(Object.keys(out).length+' posters found. No match: '+(miss.join('; ')||'none'));
