from pathlib import Path
import pymupdf as fitz
import sqlite3, re, json, csv, hashlib, unicodedata, shutil
ROOT=Path(__file__).resolve().parents[1]
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold().replace('ı','i')) if c.isalnum() and not unicodedata.combining(c))
def main():
 files={}
 for p in (ROOT/'sources/pdf').glob('*.pdf'):
  m=re.search(r'[-_]\s*([1-5])\b',p.name)
  if m:
   n=int(m[1]); assert n not in files, f'Duplicate volume {n}'; files[n]=p
 assert set(files)==set(range(1,6)), 'Expected five numbered PDFs in sources/pdf'
 for x in ['database','reports','public/covers']: (ROOT/x).mkdir(parents=True,exist_ok=True)
 dest=ROOT/'database/archive.sqlite'; tmp=dest.with_suffix('.tmp'); tmp.unlink(missing_ok=True)
 db=sqlite3.connect(tmp); db.executescript('''PRAGMA foreign_keys=ON; CREATE TABLE books(id INTEGER PRIMARY KEY,title TEXT,source TEXT,sha256 TEXT,pages INTEGER,cover TEXT); CREATE TABLE pages(book_id INTEGER REFERENCES books(id),pdf_page INTEGER,raw_text TEXT,PRIMARY KEY(book_id,pdf_page)); CREATE TABLE articles(id TEXT PRIMARY KEY,book_id INTEGER REFERENCES books(id),ordinal INTEGER,title TEXT,level INTEGER,start_page INTEGER,end_page INTEGER,text TEXT,kind TEXT); CREATE TABLE bookmarks(book_id INTEGER REFERENCES books(id),ordinal INTEGER,title TEXT,level INTEGER,pdf_page INTEGER,line INTEGER,matched INTEGER,PRIMARY KEY(book_id,ordinal)); CREATE TABLE concepts(book_id INTEGER REFERENCES books(id),term TEXT,printed_page INTEGER,pdf_page INTEGER); CREATE TABLE article_concepts(article_id TEXT REFERENCES articles(id),term TEXT,PRIMARY KEY(article_id,term));''')
 review=[]; stats=[]
 for n,p in sorted(files.items()):
  with fitz.open(p) as d:
   raw=[pg.get_text() for pg in d]; lines=[s.splitlines() for s in raw]; toc=d.get_toc(); cover=f'covers/{n}.png'; d[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(ROOT/'public'/cover)
   db.execute('INSERT INTO books VALUES(?,?,?,?,?,?)',(n,'Fikir Atlası' if n==5 else f'Fasıldan Fasıla {n}',p.name,hashlib.sha256(p.read_bytes()).hexdigest(),len(d),cover)); db.executemany('INSERT INTO pages VALUES(?,?,?)',[(n,i+1,s) for i,s in enumerate(raw)])
   starts=[]; last=(-1,-1)
   for j,(level,title,pg) in enumerate(toc,1):
    title=' '.join(title.split()); target=norm(title); candidates=[]
    if 1<=pg<=len(d):
     for i in range(len(lines[pg-1])):
      if (pg,i)<=last: continue
      for k in range(1,5):
       if norm(' '.join(lines[pg-1][i:i+k]))==target: candidates.append((i,k)); break
    if not candidates:
     for q in (pg,pg-1,pg+1):
      if not 1<=q<=len(d): continue
      for i in range(len(lines[q-1])):
       if (q,i)<=last: continue
       for k in range(1,5):
        part=lines[q-1][i:i+k]
        if norm(' '.join(x for x in part if not (n==4 and level==1 and x.strip()=='d')))==target:
         candidates.append((i,k));break
      if candidates: pg=q;break
    matched=bool(candidates); pos,k=candidates[0] if matched else (-1,0)
    db.execute('INSERT INTO bookmarks VALUES(?,?,?,?,?,?,?)',(n,j,title,level,pg,pos,int(matched)))
    if not matched: review.append([n,pg,title,'heading_not_matched']); continue
    last=(pg,pos); starts.append((j,pg,pos,k,level,title))
   for a,(j,pg,pos,k,level,title) in enumerate(starts):
    end,ep=(starts[a+1][1],starts[a+1][2]) if a+1<len(starts) else (len(d)+1,0)
    chunks=[]
    for q in range(pg,min(end+1,len(d)+1)):
     chunks.extend(lines[q-1][pos+k if q==pg else 0:ep if q==end else None])
    text='\n'.join(chunks).strip(); kind='article' if text else 'container'
    if norm(title) in ('karmaindeks','icindekiler','kaynaklarintespitindefaydalanilaneserler'): kind='reference'
    db.execute('INSERT INTO articles VALUES(?,?,?,?,?,?,?,?,?)',(f'{n:02}-{j:04}',n,j,title,level,pg,max(pg,end-(ep==0)),text,kind))
   stats.append(dict(book=n,pages=len(d),bookmarks=len(toc),matched=len(starts),unmatched=len(toc)-len(starts)))
 db.commit(); assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; assert not db.execute('PRAGMA foreign_key_check').fetchall(); summary=dict(books=5,pages=sum(x['pages'] for x in stats),bookmarks=sum(x['bookmarks'] for x in stats),matched=sum(x['matched'] for x in stats),review=len(review),article_candidates=db.execute("SELECT count(*) FROM articles WHERE kind='article'").fetchone()[0],volumes=stats); db.close()
 if dest.exists(): shutil.copy2(dest,dest.with_suffix('.previous.sqlite'))
 tmp.replace(dest)
 (ROOT/'reports/import-report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 with (ROOT/'reports/review.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f); w.writerow(['book','pdf_page','title','reason']); w.writerows(review)
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
