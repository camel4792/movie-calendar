"""Run while publishing. Gives the page a build id that changes only when the page
itself does (not for daily data), and writes version.txt for the page to compare.
The same page also goes out as app-<build>.html, an address no server has an old copy of."""
import hashlib,re
s=open('site/index.html',encoding='utf-8').read()
chk=re.search(r'<span id="chk">(.*?)</span>',s)
b=hashlib.sha1(s.replace(chk[0],'').encode()).hexdigest()
for p in 'index.html','app-'+b[:8]+'.html':open('site/'+p,'w',encoding='utf-8').write(s.replace('BUILD_ID',b))
open('site/version.txt','w',encoding='utf-8').write(b+'\n'+chk[1]+'\n')
