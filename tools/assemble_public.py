"""Compile vetted standalone updates and their index on top of the reviewed static baseline."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import datetime,json,re,shutil,sys
from study_web import apply_layout, validated_review, shell, review_html, refine_page
from course_route import course_merge
from course_core import merge_core

src=Path(sys.argv[1]); entries=Path(sys.argv[2]); out=Path(sys.argv[3])
sites={"agentsphere":"AgentSphere 技术日读","agent-authorization":"Agent 授权工程","agent-dev-picks":"Agent 开发精选","kv-cache":"KV Cache 工程攻略","agent-weekly":"开源 Agent 产品与运行时演进周报","cognitive-nightly":"认知边界夜读"}
tags={"p","strong","em","h2","h3","h4","ul","ol","li","a","code","pre","blockquote","hr","br","dl","dt","dd","table","thead","tbody","tr","th","td"}
class Article(HTMLParser):
 def handle_starttag(self,tag,attrs):
  assert tag in tags,tag
  assert all(tag=="a" and k=="href" and v and v.startswith(("https://","#")) for k,v in attrs),(tag,attrs)
def file_for(site,item):
 slug=item["slug"]
 if site=="agentsphere":
  assert re.fullmatch(r"lesson-[0-9]{2,}",slug)
  n=int(slug.removeprefix("lesson-"))
  assert n>=1 and slug==f"lesson-{n:02}",slug
 if site=="cognitive-nightly":assert slug in {"zpd-reading-guide","zpd-"+item["date"]},slug
 if site=="agent-weekly":assert slug=="weekly-"+item["date"],slug
 if site=="agent-authorization":assert re.fullmatch(r"day-(?:0[1-9]|[1-5]\d|60)",slug)
 assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) and slug not in {"index","updates"},slug
 return slug+".html"
def page(title,body):
 return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="../article.css"></head><body><main>{body}</main></body></html>'
def replace_once(data,old,new):
 assert data.count(old)==1,old
 return data.replace(old,new,1)
def update(path,change):
 path.write_text(change(path.read_text(encoding="utf-8")),encoding="utf-8")
def changepattern(data,pattern,change):
 data,count=re.subn(pattern,change,data,count=1,flags=re.S)
 assert count==1,pattern
 return data
def js_index(dest,filename,prefix,records):
 path=dest/filename
 source=path.read_text(encoding="utf-8").strip()
 assert source.startswith(prefix) and source.endswith(";"),filename
 baseline=json.loads(source[len(prefix):-1])
 baseline.extend(records)
 path.write_text(prefix+json.dumps(baseline,ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf-8")
 return baseline
class Text(HTMLParser):
 def __init__(self,html):
  super().__init__()
  self.parts=[]
  self.feed(html)
 def handle_data(self,data):
  self.parts.append(data)
def searchable(item):
 return " ".join(" ".join([item["title"],item["summary"],*Text(item["html"]).parts]).split())
def number(fname):
 return int(fname.removesuffix(".html").split("-")[-1])
def nav_link(fname,direction):
 label="上一篇" if direction=="prev" else "下一篇"
 return f'<a href="{fname}" rel="{direction}">{label}</a>'
def link_lessons(dest,slug,items):
 published={number(p.name):p.name for p in dest.glob(slug+"-*.html") if re.fullmatch(slug+r"-[0-9]+\.html",p.name)}
 new={number(fn) for _,fn in items}
 for n in sorted(new|{n-1 for n in new}|{n+1 for n in new}):
  if n not in published:continue
  prev,next=published.get(n-1),published.get(n+1)
  links=[nav_link(f,d) for f,d in [(prev,"prev"),(next,"next")] if f]
  if n in new:
   update(dest/published[n], lambda data: replace_once(data,'</main>', '<nav aria-label="前后篇">'+ " · ".join(links+['<a href="index.html">返回目录</a>']) +'</nav></main>'))
   continue
  style="lesson-nav" if slug=="day" else "prev-next"
  def extend(match):
   current=match[2]
   if prev and f'href="{prev}"' not in current:current=nav_link(prev,"prev")+current
   if next and f'href="{next}"' not in current:
    current+= (nav_link(next,"next") if slug=="day" else f'<a href="{next}" rel="next"><small>下一讲</small><span>第 {n+1:02} 篇</span></a>')
   return match[1]+current+'</nav>'
  update(dest/published[n], lambda data: changepattern(data,rf'(<nav class="{style}"[^>]*>)(.*?)</nav>',extend))
def update_authorization(dest,items):
 ordered=sorted(items,key=lambda t:number(t[1]))
 index=js_index(dest,"search.js","window.lessonIndex = ",[{"n":number(fn),"text":searchable(i)} for i,fn in ordered])
 latest=f'day-{max(i["n"] for i in index):02}.html'
 rows="".join(f'<li data-lesson="{number(fn)}"><a href="{fn}">{escape(i["title"])}</a></li>' for i,fn in ordered)
 def homepage(data):
  data=changepattern(data,r'(href=")day-\d+\.html(">读最新一篇</a>)',lambda m:m[1]+latest+m[2])
  data=changepattern(data,r'(<span class="progress">)\d+( / 60 篇</span>)',lambda m:m[1]+str(len(index))+m[2])
  return changepattern(data,r'(<ol class="entries" id="entries">.*?)(</ol>)',lambda m:m[1]+rows+m[2])
 update(dest/"index.html",homepage)
 link_lessons(dest,"day",ordered)
def update_agentsphere(dest,items):
 ordered=sorted(items,key=lambda t:number(t[1]))
 index=js_index(dest,"search-index.js","window.ADA_COURSE_INDEX = ",[
  {"path":fn,"title":i["title"],"kind":"技术日读","topic":"连载续篇","text":searchable(i)} for i,fn in ordered])
 lessons=[i["path"] for i in index if re.fullmatch(r"lesson-\d+\.html",i["path"])]
 latest=max(lessons,key=number)
 rows="".join(f'<li><a class="lesson-link" href="{fn}"><span class="lesson-num">{number(fn):02}</span><span class="lesson-name">{escape(i["title"])}</span><span class="lesson-end" aria-hidden="true">阅读</span></a></li>' for i,fn in ordered)
 def homepage(data):
  data=replace_once(data,'<a class="secondary" href="#ui-intro">课程导读</a>',f'<a class="secondary" href="{latest}">读最新一篇</a><a class="secondary" href="#ui-intro">课程导读</a>')
  data=changepattern(data,r'(aria-label="\d+ 个专题，共 )\d+( 篇")',lambda m:f'{m[1]}{len(lessons)}{m[2]}')
  data=changepattern(data,r'(<strong>)\d+(</strong><span>篇内容</span>)',lambda m:f'{m[1]}{len(lessons)}{m[2]}')
  return changepattern(data,r'(<section class="home-contents" aria-labelledby="ui-curriculum">.*?)(</section>\s*<section[^>]*aria-labelledby="ui-intro")',
   lambda m:m[1]+'<section class="topic-block" aria-labelledby="public-serial"><h3 id="public-serial">连载续篇</h3><ol class="lesson-list">'+rows+'</ol></section>'+m[2])
 update(dest/"index.html",homepage)
 link_lessons(dest,"lesson",ordered)
def update_picks(dest,items):
 def homepage(data):
  def merge(m):
   cards=re.findall(r'<li><article>.*?</article></li>',m[2],re.S)
   assert cards and "".join(cards)==m[2]
   for i,fn in items:
    cards.append(f'<li><article><h3><a href="{fn}">{escape(i["title"])}</a></h3><p>{escape(i["summary"])}</p><p class="meta">收录 <time datetime="{i["date"]}">{i["date"]}</time></p></article></li>')
   cards.sort(key=lambda card:re.search(r'<time datetime="(\d{4}-\d\d-\d\d)"',card)[1],reverse=True)
   return m[1]+"".join(cards)+m[3]
  return changepattern(data,r'(<ul class="entries">)(.*?)(</ul>)',merge)
 update(dest/"index.html",homepage)

def archive_cards(items):
 ordered=sorted(items,key=lambda t:t[0]["date"],reverse=True)
 return "".join(f'<li><article><h3><a href="{fn}">{escape(i["title"])}</a></h3><p>{escape(i["summary"])}</p><p class="meta"><time datetime="{i["date"]}">{i["date"]}</time></p></article></li>' for i,fn in ordered)

def update_weekly(dest,items):
 cards=archive_cards(items)
 update(dest/"index.html",lambda data:replace_once(data,'<ul class="entries"></ul>',f'<ul class="entries">{cards}</ul>'))

def update_nightly(dest,items):
 guides=[(i,fn) for i,fn in items if i["slug"]=="zpd-reading-guide"]
 editions=[(i,fn) for i,fn in items if i["slug"]!="zpd-reading-guide"]
 def homepage(data):
  data=replace_once(data,'<ul class="entries" id="nightly-guide-entries"></ul>',f'<ul class="entries" id="nightly-guide-entries">{archive_cards(guides)}</ul>')
  return replace_once(data,'<ul class="entries" id="nightly-editions"></ul>',f'<ul class="entries" id="nightly-editions">{archive_cards(editions)}</ul>')
 update(dest/"index.html",homepage)

assert not out.exists(),out
shutil.copytree(src,out)
reviews = {}
for site,name in sites.items():
 dest=out/site
 items=[]
 for f in sorted((entries/site).glob("*.json")):
  item=json.loads(f.read_text())
  core={"slug","title","date","summary","html"}
  assert set(item) in (core,core|{"review"})
  assert all(isinstance(item[k],str) and item[k].strip() for k in core)
  if "review" in item:
   assert site!="kv-cache"
   reviews.setdefault(site,{})[item["slug"]]=validated_review(item["review"])
  assert datetime.date.fromisoformat(item["date"]).isoformat()==item["date"]
  assert len(item["title"])<=120 and len(item["summary"])<=350 and len(item["html"])<=65000
  fname=file_for(site,item)
  assert fname==f.stem+".html" and not (dest/fname).exists(),fname
  Article().feed(item["html"])
  html=f'<nav><a href="index.html">返回专题</a> · <a href="updates.html">更新索引</a></nav><p class="date">{escape(item["date"])}</p><h1>{escape(item["title"])}</h1><p>{escape(item["summary"])}</p>'+item["html"]
  (dest/fname).write_text(page(item["title"],html),encoding="utf-8")
  items.append((item,fname))
 if not items:continue
 sorted_items=sorted(items,key=lambda t:(t[0]["date"],t[1]),reverse=True)
 listing="".join(f'<li><a href="{fn}">{escape(i["title"])}</a> · {i["date"]}<p>{escape(i["summary"])}</p></li>' for i,fn in sorted_items)
 (dest/"updates.html").write_text(page(name+"｜更新索引",f'<nav><a href="index.html">返回专题</a></nav><h1>更新索引</h1><ol>{listing}</ol>'),encoding="utf-8")
 if site=="cognitive-nightly":
  update_nightly(dest,items)
  continue
 if site=="agent-weekly":
  update_weekly(dest,items)
  continue
 if site in {"agentsphere","agent-authorization","agent-dev-picks"}:
  {"agentsphere":update_agentsphere,"agent-authorization":update_authorization,"agent-dev-picks":update_picks}[site](dest,items)
  continue
 idx=dest/"index.html"; old=idx.read_text(); assert old.count("</main>")==1
 idx.write_text(old.replace("</main>",'<section class="public-updates" style="padding:1rem"><h2>后续更新</h2><ol>'+listing+'</ol></section></main>'),encoding="utf-8")

if (out/"study-web"/"study.css").is_file():
 apply_layout(out, entries, reviews)
 course_merge(out)
 if (entries/"core-curriculum.json").is_file():merge_core(out, entries/"core-curriculum.json", shell, review_html, refine_page)

# Preserve old shared guide links without adding the guide to Picks' article list or count.
if (out/"cognitive-nightly"/"zpd-reading-guide.html").is_file():
 (out/"agent-dev-picks"/"zpd-reading-guide.html").write_text(
  page("认知边界夜读 · 已迁移",'<h1>认知边界夜读已移到独立栏目</h1><p><a href="../cognitive-nightly/zpd-reading-guide.html">打开认知边界夜读导读</a></p>'),
  encoding="utf-8")
