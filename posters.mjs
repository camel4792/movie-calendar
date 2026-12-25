// Looks up a TMDB poster for each film in movies.txt and writes posters.json.
import {readFile,writeFile} from 'node:fs/promises';
const key=(process.env.TMDB_KEY||'').trim(),out={},miss=[];
const slug=t=>t.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const norm=t=>slug(t).replace(/^the-|-the-movie$/g,'').replace(/-and-/g,'-');
const alias={"Ocean's Eleven prequel":"Ocean's Prequel",'TMNT: Mutant Mayhem sequel':'Teenage Mutant Ninja Turtles: Mutant Mayhem 2','Zero A.D.: The Birth of Christ':'Zero A.D.'};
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
else for(const l of (await readFile('movies.txt','utf8')).trim().split('\n')){
  const [date,title]=l.split('|'),y=+date.slice(0,4),q=alias[title]||title;
  if(title.startsWith('Untitled'))continue;
  try{
    const c=(await search(q)).filter(m=>m.poster_path&&(norm(m.title)===norm(q)||norm(m.original_title)===norm(q))&&(!m.release_date||Math.abs(+m.release_date.slice(0,4)-y)<=1));
    c.sort((a,b)=>Math.abs(new Date(a.release_date||'2100')-new Date(date))-Math.abs(new Date(b.release_date||'2100')-new Date(date)));
    c[0]?out[slug(title)]=c[0].poster_path:miss.push(title);
  }catch(e){if(/key/.test(e.message))throw e;miss.push(title+' ('+e.message+')')}
  await new Promise(r=>setTimeout(r,60));
}
await writeFile('posters.json',JSON.stringify(out));
console.log(Object.keys(out).length+' posters found. No match: '+(miss.join('; ')||'none'));
