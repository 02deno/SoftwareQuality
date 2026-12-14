"""Build hosted page from the same local reviewer form. Never read local responses."""
from pathlib import Path

here = Path(__file__).resolve().parent
site = here.parent/"site"
template = (here/"viewer.html").read_text(encoding="utf8")
template = template.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
form = (here/"study.html").read_text(encoding="utf8")
form = form.replace("const fresh=await api('load')","const fresh=await api('load',{batch:s.batch})")
form = form[:form.index("window.addEventListener('focus'")] + form[form.index("function welcome(s)"):]
form = form.replace(
    "const headers=['person'", "const headers=['batch','person'")
form = form.replace("el('refresh').onclick=()=>location.reload();","setup(s);")
form = form.replace("api('load').then(render).catch(e=>panel.textContent=e.message);",
                    "api('load').then(render).catch(e=>showEntry(e));")
form = form.replace("s.total===5?'PİLOT':'ANA ÇALIŞMA'","s.pool==='P'?'PİLOT':'ANA ÇALIŞMA'")
form = form.replace("s.rev?'Taslak yüklendi'","Object.keys(s.answer).length?'Taslak yüklendi'")
form = form.replace("api('load').then(render).catch(e=>showEntry(e));", """
const resume=token.startsWith('join-')&&rememberKey('resume:'+token)
if(resume&&/^[a-f0-9]{64}$/.test(resume))location.replace('/#'+resume)
else api('load').then(render).catch(e=>showEntry(e));""")
form = form.replace("if(s.welcome)return welcome(s);", """
 if(s.closed){document.body.className='';panel.textContent=s.closed;return}
 if(s.welcome){
  welcome(s)
  if(s.dynamic){
   el('start').onclick=joinGroup
   panel.querySelector('p').textContent='İki Python patch’ini karşılaştıracaksınız. En fazla '+s.total+' görev atanır. Aynı cihaz ve tarayıcıdan devam edin. Kişisel bağlantınızı paylaşmayın.'
   panel.querySelectorAll('p')[1].textContent='Kod yazmanız gerekmiyor. Kararınızı gerekçelendirin. Satır belirtmek isteğe bağlı. 24 saat işlem yapmazsanız gönderdiğiniz yanıtlar saklanır ve kalan görevler başkalarına açılır. Devam etmek için bu tarayıcıda rastgele bir katılımcı anahtarı saklanır.'
  }
  return
 }""")
admin = (site/"admin.html").read_text(encoding="utf8")
analysis = (here/"analytics.html").read_text(encoding="utf8")
html = template.replace("__PILOT_DATA__", "[]").replace("</html>",admin+analysis+form+"</html>")
(site/"index.html").write_text(html.replace(" →","").replace(" ↗",""),encoding="utf8")
