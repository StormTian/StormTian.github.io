"""Compile vetted standalone updates and their index on top of the reviewed static baseline."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import datetime,json,re,shutil,sys

src=Path(sys.argv[1]); entries=Path(sys.argv[2]); out=Path(sys.argv[3])
sites={"agentsphere":"AgentSphere 技术日读","agent-authorization":"Agent 授权工程","agent-dev-picks":"Agent 开发精选","kv-cache":"KV Cache 工程攻略"}
tags={"p","strong","em","h2","h3","h4","ul","ol","li","a","code","pre","blockquote","hr","br","dl","dt","dd","table","thead","tbody","tr","th","td"}
class Article(HTMLParser):
 def handle_starttag(self,tag,attrs):
  assert tag in tags,tag
  assert all(tag=="a" and k=="href" and v and v.startswith(("https://","#")) for k,v in attrs),(tag,attrs)
def file_for(site,item):
 slug=item["slug"]
 if site=="agentsphere":assert re.fullmatch(r"lesson-[0-9]{2,}",slug)
 if site=="agent-authorization":assert re.fullmatch(r"day-(?:0[1-9]|[1-5]\d|60)",slug)
 assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) and slug not in {"index","updates"},slug
 return slug+".html"
def page(title,body):
 return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><link rel="stylesheet" href="../article.css"></head><body><main>{body}</main></body></html>'
assert not out.exists(),out
shutil.copytree(src,out)
for site,name in sites.items():
 dest=out/site
 items=[]
 for f in sorted((entries/site).glob("*.json")):
  item=json.loads(f.read_text())
  assert set(item)=={"slug","title","date","summary","html"}
  assert all(isinstance(v,str) and v.strip() for v in item.values())
  assert datetime.date.fromisoformat(item["date"]).isoformat()==item["date"]
  assert len(item["title"])<=120 and len(item["summary"])<=350 and len(item["html"])<=65000
  fname=file_for(site,item)
  assert fname==f.stem+".html" and not (dest/fname).exists(),fname
  Article().feed(item["html"])
  html=f'<nav><a href="index.html">回到专题</a> · <a href="updates.html">更新索引</a></nav><p class="date">{escape(item["date"])}</p><h1>{escape(item["title"])}</h1><p>{escape(item["summary"])}</p>'+item["html"]
  (dest/fname).write_text(page(item["title"],html),encoding="utf-8")
  items.append((item,fname))
 if not items:continue
 sorted_items=sorted(items,key=lambda t:(t[0]["date"],t[1]),reverse=True)
 listing="".join(f'<li><a href="{fn}">{escape(i["title"])}</a> · {i["date"]}<p>{escape(i["summary"])}</p></li>' for i,fn in sorted_items)
 (dest/"updates.html").write_text(page(name+"｜更新索引",f'<nav><a href="index.html">回到专题</a></nav><h1>更新索引</h1><ol>{listing}</ol>'),encoding="utf-8")
 idx=dest/"index.html"; old=idx.read_text(); assert old.count("</main>")==1
 idx.write_text(old.replace("</main>",'<section class="public-updates" style="padding:1rem"><h2>后续更新</h2><ol>'+listing+'</ol></section></main>'),encoding="utf-8")
