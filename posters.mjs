// Looks up a TMDB poster for each film in movies.txt and writes posters.json.
import {readFile,writeFile} from 'node:fs/promises';
const key=(process.env.TMDB_KEY||'').trim(),out={},miss=[];
const slug=t=>t.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const plain=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.'’]/g,'');
const norm=t=>slug(plain(t)).replace(/^the-|-the-movie$/g,'').replace(/-and-/g,'-');
const alias={"Ocean's Eleven prequel":"Ocean's Prequel",'TMNT: Mutant Mayhem sequel':'Teenage Mutant Ninja Turtles: Mutant Mayhem 2'};
async function search(q){
  const u=new URL('https://api.themoviedb.org/3/search/movie');u.searchParams.set('query',q);
  const h={accept:'application/json'};
  if(key.length>40)h.authorization='Bearer '+key;else u.searchParams.set('api_key',key);
  const r=await fetch(u,{headers:h});
  if(r.status===401)throw new Error('TMDB rejected the key');
  if(!r.ok)throw new Error('TMDB error '+r.status);
  return (await r.json()).results||[];
}
if(!key)console.log('No TMDB_KEY secret yet: publishing with drawings.');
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
    c[0]?out[slug(title)]=c[0].poster_path:miss.push(title);
  }catch(e){if(/key/.test(e.message))throw e;miss.push(title+' ('+e.message+')')}
  await new Promise(r=>setTimeout(r,60));
}
await writeFile('posters.json',JSON.stringify(out));
console.log(Object.keys(out).length+' posters found. No match: '+(miss.join('; ')||'none'));
