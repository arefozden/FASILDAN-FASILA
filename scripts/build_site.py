from pathlib import Path
import sqlite3,json,re,html,shutil,collections,os,posixpath
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'; BASE='/FASILDAN-FASILA/'
def esc(x): return html.escape(str(x),quote=True)
def link(path,label): return f'<a href="{BASE}{path}">{esc(label)}</a>'
NAV=[('','Ana Sayfa'),('kitaplar/','Kitaplar'),('yazilar/','Yazılar'),('kavramlar/','Kavramlar'),('kesfet/','Keşfet'),('arama/','Arama'),('okuma-listem/','Okuma Listem'),('istatistikler/','İstatistikler'),('hakkinda/','Hakkında')]
def page(path,title,body,article=False):
 p=OUT/path/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | Fasıldan Fasıla</title><link rel="canonical" href="https://arefozden.github.io{BASE}{path}"><link rel="stylesheet" href="{BASE}style.css"><script defer src="{BASE}site.js"></script></head><body><header><div class="wrap"><a class="brand" href="{BASE}">Fasıldan Fasıla <small>DİJİTAL KÜTÜPHANE</small></a><button id="theme" aria-label="Tema değiştir">◐</button><nav>{' '.join(link(*x) for x in NAV)}</nav></div></header><main class="wrap {'reading-page' if article else ''}" {'data-pagefind-body' if article else 'data-pagefind-ignore'}>{body}</main><footer><div class="wrap footer-wrap"><div class="foot"><div><a class="brand" href="{BASE}">Fasıldan Fasıla<small>DİJİTAL KÜTÜPHANE</small></a><p>Fasıldan Fasıla serisini kitap, yazı ve kavram üzerinden keşfedin.</p></div><div><h2>Kütüphaneyi Keşfet</h2>{' '.join(link(*x) for x in [NAV[1],NAV[2],NAV[3],NAV[4],NAV[5]])}</div><div><h2>Bilgi ve Hizmetler</h2>{' '.join(link(*x) for x in [NAV[8],NAV[7],NAV[6]])}<a href="https://arefozden.github.io/SIZINTI/">Sızıntı Dijital Arşiv</a><a href="https://arefozden.github.io/CAG-VE-NESIL/">Çağ ve Nesil</a></div></div><div class="legal"><p>Yazı ve görsellerin yayın hakları ilgili hak sahiplerine aittir.</p><div class="footer-bottom"><span>© {__import__('datetime').date.today().year} Fasıldan Fasıla Dijital Kütüphanesi</span><a href="https://arefozden.github.io/">Developed by <strong>JAO</strong> ↗</a></div></div></div></footer></body></html>''',encoding='utf-8')
def clean(t):
 # Only join physical line endings; retain internal hyphens and original spelling.
 lines=[re.sub(r'[ \t]+',' ',x).strip() for x in t.splitlines()]
 paras=[]; current=''
 for line in lines:
  if not line:
   if current: paras.append(current); current=''
   continue
  if current and re.search(r'[^\W\d_]-$',current) and re.match(r'[a-zçğıöşüâîû]',line):
   current=current[:-1]+line
  elif current and re.search(r'[.!?…][”’»)]?$',current) and re.match(r'[A-ZÇĞİÖŞÜÂÎÛ“]',line):
   paras.append(current);current=line
  else: current=(current+' '+line).strip()
 if current: paras.append(current)
 return '\n\n'.join(paras)
def reader_html(t):
 t=re.sub(r'(?m)^\s*Sayfa \d+ / \d+\s*$','',t)
 return ''.join('<p>'+esc(x)+'</p>' for x in clean(t).split('\n\n') if x)
def main():
 db=sqlite3.connect(ROOT/'database/archive.sqlite');db.row_factory=sqlite3.Row
 books=[dict(r) for r in db.execute('select * from books order by id')]; arts=[dict(r) for r in db.execute("select * from articles where kind='article' order by book_id,ordinal")]; concepts=collections.defaultdict(list); tags=collections.defaultdict(set)
 for r in db.execute('select distinct term,article_id from article_concepts order by term'): concepts[r['term']].append(r['article_id']);tags[r['article_id']].add(r['term'])
 refs=[dict(r) for r in db.execute('select distinct * from concepts order by term,book_id,printed_page')];
 for a in db.execute("select * from articles where kind='reference' and title='Karma İndeks'"):
  for line in a['text'].splitlines():
   m=re.fullmatch(r'(.+?)\s{2,}(\d+(?:,\s*\d+)*)',line.strip())
   if m:
    for num in m[2].split(','):
     refs.append(dict(term=m[1],book_id=a['book_id'],printed_page=int(num),pdf_page='doğrulanmadı'))
 db.close(); arts=[a for a in arts if not (a['book_id']>=4 and a['level']==1 and a['title']!='Takdim')]; assert len(books)==5 and len(arts)>1000
 if OUT.exists(): shutil.rmtree(OUT)
 OUT.mkdir();shutil.copytree(ROOT/'public/covers',OUT/'covers');
 for f in (ROOT/'web').iterdir(): shutil.copy2(f,OUT/f.name)
 for f in (ROOT/'public').glob('google*.html'): shutil.copy2(f,OUT/f.name)
 byid={a['id']:a for a in arts};bn={b['id']:b for b in books}; bybook={b['id']:[a for a in arts if a['book_id']==b['id']] for b in books}
 def al(a):return link('yazi/'+a['id']+'/',a['title'])
 def listing(items):return '<ul class="entries">'+''.join(f'<li>{al(a)} <small>{esc(bn[a["book_id"]]["title"])} · PDF {a["start_page"]}</small></li>' for a in items)+'</ul>'
 cards=''.join(f'<a class="book" href="{BASE}kitap/{b["id"]}/"><img src="{BASE}{esc(b["cover"])}" alt="{esc(b["title"])} kapağı" loading="lazy"><strong>{b["id"]}. {esc(b["title"])}</strong><small>{len(bybook[b["id"]])} yazı</small></a>' for b in books)
 page('','Ana Sayfa',f'<section class="hero"><p class="eyebrow">5 KİTAP · {len(arts)} METİN</p><h1>Fasıldan Fasıla<br>Dijital Kütüphanesi</h1><p>M. Fethullah Gülen’in Fasıldan Fasıla serisini kitap, yazı ve kavram üzerinden keşfedin.</p>{link("kitaplar/","Kitapları keşfet")} · {link("arama/","Metinlerde ara")}</section><h2>Kitaplar</h2><div class="books">{cards}</div><h2>Okumaya devam et</h2><div id="resume">Henüz okuma geçmişi yok.</div>')
 page('kitaplar/','Kitaplar',f'<h1>Kitaplar</h1><div class="books">{cards}</div>');page('yazilar/','Yazılar','<h1>Yazılar</h1>'+link('soru-cevap/','Soru ve Cevaplar')+listing(arts));page('soru-cevap/','Soru ve Cevaplar','<h1>Soru ve Cevaplar</h1><p>Metinde açık Soru ve Cevap işaretleri bulunan bölümler.</p>'+listing([a for a in arts if re.search(r'(?im)^\s*Soru\s*:',a['text']) and re.search(r'(?im)^\s*Cevap\s*:',a['text'])]))
 for b in books:
  aa=bybook[b['id']];page(f'kitap/{b["id"]}/',b['title'],f'<div class="bookhead"><img src="{BASE}{esc(b["cover"])}" alt="Kapak"><div><p>Fasıldan Fasıla · {b["id"]}</p><h1>{esc(b["title"])}</h1><p>{len(aa)} yazı · {b["pages"]} PDF sayfası</p><p data-book="{b["id"]}"></p></div></div><h2>İçindekiler</h2>'+listing(aa))
  for i,a in enumerate(aa):
   aid=a['id']; related=sorted((x for x in arts if x['id']!=aid),key=lambda x:(-len(tags[aid]&tags[x['id']]),x['id']));related=[x for x in related if tags[aid]&tags[x['id']]][:5]
   prev=al(aa[i-1]) if i else '';nxt=al(aa[i+1]) if i+1<len(aa) else ''
   body=f'''<p>{link('kitap/'+str(b['id'])+'/',b['title'])} / PDF {a['start_page']}–{a['end_page']}</p><h1>{esc(a['title'])}</h1><div class="tools" data-pagefind-ignore><button id="save">Kaydet</button><button id="done">Okundu</button><button id="smaller">A−</button><button id="larger">A+</button><button id="speak">Sesli oku</button><button id="stop">Durdur</button><label>Genişlik <select id="width"><option value="650">Dar</option><option value="850">Normal</option><option value="1100">Geniş</option></select></label><label>Satır aralığı <select id="spacing"><option value="1.5">Sık</option><option value="1.75">Normal</option><option value="2">Geniş</option></select></label><button id="focus" aria-pressed="false">Odak modu</button><button id="cite">Kaynakçayı kopyala</button></div><div class="read-progress" role="progressbar" aria-label="Okuma ilerlemesi" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div><article id="reader" data-id="{aid}" data-book="{b['id']}" data-title="{esc(a['title'])}" data-cite="{esc(b['title']+' — '+a['title']+', PDF '+str(a['start_page']))}">{reader_html(a['text'])}</article><section data-pagefind-ignore><label for="note">Kişisel not</label><textarea id="note" rows="4"></textarea><p>{prev} · {nxt}</p><h2>Benzer yazılar</h2>{listing(related)}</section>''';page('yazi/'+aid+'/',a['title'],body,True)
 grouped=collections.defaultdict(list)
 for r in refs:grouped[r['term']].append(r)
 terms=sorted(grouped,key=str.casefold); rows=[]
 for i,t in enumerate(terms):
  rr=grouped[t]; aa=[byid[x] for x in concepts[t] if x in byid];path=f'kavram/{i+1}/';rows.append(f'<li>{link(path,t)} <small>{len(rr)} referans</small></li>');page(path,t,f'<h1>{esc(t)}</h1><h2>İndeks referansları</h2><ul>'+''.join(f'<li>{link("kitap/"+str(r["book_id"])+"/",bn[r["book_id"]]["title"])} · basılı s. {r["printed_page"]} (PDF {r["pdf_page"]})</li>' for r in rr)+'</ul><h2>Eşleştirilen yazılar (henüz doğrulanmadı)</h2>'+listing(aa))
 page('kavramlar/','Kavramlar','<h1>Kavramlar</h1><p>4. ve 5. ciltlerin karma indekslerinden otomatik çıkarılan tek satırlı referanslar; PDF sayfa eşleşmeleri henüz doğrulanmadı.</p><input id="filter" placeholder="Kavram ara" aria-label="Kavram ara"><ul class="entries" id="filterlist">'+''.join(rows)+'</ul>')
 page('kesfet/','Keşfet','<h1>Keşfet</h1><h2>Sık geçen indeks kavramları</h2><div class="chips">'+''.join(link(f'kavram/{terms.index(t)+1}/',t) for t in sorted(terms,key=lambda t:-len(grouped[t]))[:40])+'</div><h2>Her kitaptan bir yazı</h2>'+listing([bybook[b['id']][1] for b in books]))
 page('arama/','Arama',f'<h1>Metinlerde ara</h1><link rel="stylesheet" href="{BASE}pagefind/pagefind-ui.css"><div id="search"></div><script src="{BASE}pagefind/pagefind-ui.js"></script><script>window.addEventListener("DOMContentLoaded",()=>{{if(window.PagefindUI)new PagefindUI({{element:"#search",showImages:false,baseUrl:"{BASE}"}});else document.getElementById("search").textContent="Arama indeksi henüz oluşturulmadı."}})</script>')
 page('okuma-listem/','Okuma Listem','<h1>Okuma Listem</h1><p>Bilgiler bu tarayıcıda saklanır.</p><div id="library"></div>');page('istatistikler/','İstatistikler',f'<h1>İstatistikler</h1><p>5 kitap · {len(arts)} metin · {sum(b["pages"] for b in books)} PDF sayfası · {len(refs)} benzersiz indeks referansı</p>');page('hakkinda/','Hakkında','<h1>Hakkında</h1><p>Fasıldan Fasıla serisinin dijital okuma ve araştırma kütüphanesi. Metinler kaynak PDF dosyalarından otomatik aktarılmıştır. İndeks eşleşmeleri ve metin biçimi kontrol gerektirebilir.</p><p>Yayın hakları ilgili hak sahiplerine aittir.</p>')
 (OUT/'catalog.json').write_text(json.dumps([dict(id=a['id'],title=a['title'],book=a['book_id']) for a in arts],ensure_ascii=False),encoding='utf-8');(OUT/'.nojekyll').touch();(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>https://arefozden.github.io'+BASE+('' if p.parent==OUT else p.parent.relative_to(OUT).as_posix()+'/')+'</loc></url>' for p in sorted(OUT.rglob('index.html')))+'</urlset>',encoding='utf-8');(OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://arefozden.github.io'+BASE+'sitemap.xml\n',encoding='utf-8');print('Built',len(list(OUT.rglob('index.html'))),'pages')
if __name__=='__main__':main()
