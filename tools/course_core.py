"""Render the revised, deduplicated core and keep historical lesson URLs available."""
from pathlib import Path
from html import escape
import json,re
from course_route import path_for,read,write,replace_main

GROUPS=[
(1,"执行内核","理解执行循环、计划以及任务交接。"),
(2,"上下文与数据","把模型输入、记忆、指标定义与数据证据分开。"),
(3,"工具、安全与授权","从工具与沙箱，到身份、委托及审批边界。"),
(4,"长任务运行时","持久化、重试、停止与资源交接。"),
(5,"发布与治理","执行门禁、版本验收、真实试用及回滚。"),
(6,"评估与持续改进","构建回归题库、线上抽样及反馈闭环。"),
]
def e(s):return escape(str(s),quote=True)
def slug(n):return f"core-{n:02}"
def old_paths():return {path_for(f"L{i:02}") for i in range(1,45)}|{path_for(f"D{i:02}") for i in range(1,20)}
def core_href(path):return path.split("/")[1] if path.startswith("agentsphere/") else "../"+path
def core_title(x):return f"第 {x['n']:02} 讲｜{x['title']}"
def body_of(x):
 pieces=[]
 for idx,s in enumerate(x["sections"],1):
  assert len(s) in (2,3) and isinstance(s[1],list) and all(isinstance(y,str) and y for y in s[1])
  pieces.append(f'<h2 id="core-section-{idx}">{e(s[0])}</h2>'+''.join(f'<p>{e(p)}</p>' for p in s[1]))
  if len(s)==3:pieces.append(f'<pre><code>{e(s[2])}</code></pre>')
 return "".join(pieces)
def review_validate(r):
 assert len(r["options"])==3 and len(set(r["options"]))==3 and type(r["answer"]) is int and 0<=r["answer"]<3
def load_core(data):
 rows=json.loads(read(data))
 assert [x["n"] for x in rows]==list(range(1,20))
 seen=[]
 for x in rows:
  assert 1<=x["group"]<=6 and 3<=len(x["sections"])<=6 and x["title"] and x["summary"]
  assert x["old"] and all(re.fullmatch(r"[LD]\d{2}",k) for k in x["old"])
  seen.extend(path_for(k) for k in x["old"])
  review_validate(x["review"])
  assert x["refs"] and all(u.startswith("https://") for _,u in x["refs"])
 assert len(seen)==63 and set(seen)==old_paths()
 return rows
def plain_core(x):
 return " ".join([x["title"],x["summary"],*(p for s in x["sections"] for p in [s[0],*s[1],*s[2:]])])
def merge_core(out, data, shell, review_html, refine, private=False):
 out=Path(out); rows=load_core(data); root=out/"agentsphere"
 index=root/"index.html"; src=read(index)
 archived=old_paths()
 assert all((out/p).is_file() for p in archived)
 future=sorted((p.name for p in root.glob("lesson-*.html") if re.fullmatch(r"lesson-\d+\.html",p.name) and int(p.stem.split("-")[1])>=45),key=lambda s:int(s.split("-")[1].split(".")[0]))
 # Old route remains navigable and searchable, but is not the main curriculum.
 archive=src
 archive=re.sub(r"<h1>.*?</h1>","<h1>原讲义归档</h1>",archive,count=1,flags=re.S)
 archive=re.sub(r"<title>.*?</title>","<title>原讲义归档｜Agent 工程实战</title>",archive,count=1,flags=re.S)
 archive=archive.replace('<p>同一个 Agent，从执行、权限约束到上线与回归。按主题读旧课，每天继续一篇新课。</p>','<p>保留合并前的所有原讲义与练习，作为深读和追溯材料。<a href="index.html">返回精校主线</a></p>')
 if private:archive=archive.replace('data-module="engineering"','data-module="engineering-archive"')
 else:archive=archive.replace('src="search-index.js"','src="archive-search-index.js"')
 # Retain the original 63 links only in archive; later lesson-45+ belong to main.
 for f in future:archive=re.sub(r'<li><a class="lesson-link" href="'+re.escape(f)+r'">.*?</a></li>','',archive,count=1,flags=re.S)
 archive=re.sub(r'<section class="topic-block" id="topic-07">.*?</section>','',archive,count=1,flags=re.S)
 archive=re.sub(r'<a href="#topic-07">.*?</a>','',archive,count=1,flags=re.S)
 # Any earlier crosslinks to the newest lesson in the archived hero are misleading.
 archive=re.sub(r'<a class="secondary" href="lesson-\d+\.html">读最新一篇</a>','<a class="secondary" href="index.html">读精校版</a>',archive,count=1)
 archive=re.sub(r'共 \d+ 篇','共 63 篇',archive,count=1)
 write(root/"archive.html",archive)
 for i,x in enumerate(rows):
  title=core_title(x); section_ids=[f'<a href="#core-section-{j}">{e(s[0])}</a>' for j,s in enumerate(x["sections"],1)]
  toc='<nav class="lesson-toc" aria-label="本页目录"><p>本页目录</p>'+''.join(section_ids)+'<a href="#after-class-review">课后回顾</a></nav>'
  refs='<h2>参考资料</h2><ul>'+''.join(f'<li><a href="{e(u)}">{e(label)}</a></li>' for label,u in x["refs"])+'</ul>'
  old='<details class="lesson-review"><summary><span class="review-heading">原讲义与深读</span></summary><div class="review-body"><ul>'+''.join(f'<li><a href="{core_href(path_for(k))}">{k} · {e(original_title(out/path_for(k)))}</a></li>' for k in x["old"])+'</ul></div></details>'
  links='<a class="lesson-back" href="index.html">返回课程</a>'
  if i:links+=f'<a class="lesson-next" href="{slug(rows[i-1]["n"])}.html" rel="prev">上一篇</a>'
  next_=(slug(rows[i+1]["n"])+".html") if i+1<len(rows) else (future[0] if future else None)
  if next_:links+=f'<a class="lesson-next" href="{next_}" rel="next">下一篇</a>'
  body=f'<main class="lesson-layout" id="ui-content"><article class="reading lesson" id="main"><header class="lesson-title"><h1>{e(title)}</h1><p>{e(x["summary"])}</p><p class="meta">以下为合成教学案例与设计验证思路，不代表真实生产运行。</p></header><div class="study-prose">{body_of(x)}{refs}</div>{review_html(x["review"])}{old}<nav class="lesson-end" aria-label="课程导航">{links}</nav></article>{toc}</main>'
  html=refine(shell(title,body,site="agentsphere"))
  html=re.sub(r'(<a class="brand" href="index.html">).*?(</a>)',r'\1Agent 工程实战\2',html,count=1,flags=re.S)
  write(root/(slug(x["n"])+".html"),html)
  # Link every former article to exactly one rewritten destination, preserving original body and quiz.
  for k in x["old"]:
   p=out/path_for(k);s=read(p);href=(slug(x["n"])+".html") if p.parent==root else "../agentsphere/"+slug(x["n"])+".html"
   banner=f'<p class="lesson-source"><a href="{href}">已整合进第 {x["n"]:02} 讲｜{e(x["title"])}</a></p>'
   s,n=re.subn(r'(</header>)(\s*<div class="study-prose">)',lambda m:m[1]+banner+m[2],s,count=1,flags=re.S)
   if not n:s,n=re.subn(r'(<nav class="lesson-end"[^>]*>)',lambda m:banner+m[1],s,count=1)
   assert n,p
   write(p,s)
 # Link fresh lessons to condensed main neighbors; never use last archive article as the preface.
 for i,f in enumerate(future):
  p=root/f;s=read(p);prev=future[i-1] if i else "core-19.html";nxt=future[i+1] if i+1<len(future) else None
  links='<a class="lesson-back" href="index.html">返回统一目录</a>'+f'<a class="lesson-next" href="{prev}" rel="prev">上一篇</a>'
  if nxt:links+=f'<a class="lesson-next" href="{nxt}" rel="next">下一篇</a>'
  s,n=re.subn(r'(<nav class="lesson-end"[^>]*>).*?</nav>',lambda m:m[1]+links+"</nav>",s,count=1,flags=re.S);assert n
  write(p,s)
 sections=[];jumps=[]
 for group,name,desc in GROUPS:
  rec=[x for x in rows if x["group"]==group]
  jumps.append(f'<a href="#topic-{group:02}">{e(name)}</a>')
  listing=''.join(f'<li><a class="lesson-link" href="{slug(x["n"])}.html"><span class="lesson-num">{x["n"]:02}</span><span class="lesson-name">{e(x["title"])}</span></a></li>' for x in rec)
  sections.append(f'<section class="topic-block" id="topic-{group:02}"><div class="topic-top"><h3>{e(name)}</h3><span class="directory-count">{len(rec)} 讲</span></div><p>{e(desc)}</p><ol class="lesson-list">{listing}</ol></section>')
 if future:
  jumps.append('<a href="#topic-07">进阶实战</a>')
  links=[]
  for i,f in enumerate(future,1):
   title=re.sub(r"^(?:第\s*\d+\s*(?:篇|讲)|进阶\s*\d+)[｜|]\s*","",original_title(root/f))
   links.append(f'<li><a class="lesson-link" href="{f}"><span class="lesson-num">{19+i:02}</span><span class="lesson-name">{e(title)}</span></a></li>')
  sections.append('<section class="topic-block" id="topic-07"><div class="topic-top"><h3>进阶实战</h3></div><ol class="lesson-list">'+''.join(links)+'</ol></section>')
 search=""
 if private:
  m=re.search(r'<section class="private-search".*?</section><script.*?</script><script.*?</script>',src,re.S);assert m
  search=m[0]
 latest=f'<a href="{future[-1]}">最新进阶</a>' if future else ""
 count=len(rows)+len(future)
 body=f'<section class="hero"><h1>Agent 工程实战</h1><span class="directory-count">{count} 讲</span></section>{search}<p>以一个投放分析 Agent 为例，从执行、权限与运行时，逐步走到上线和评估。原 63 篇的重复机制已融为 19 讲精校主线；原讲义与练习可按需深读。</p><nav class="guide-links" aria-label="课程入口"><a class="secondary" href="core-01.html">开始学习</a>{latest}<a href="archive.html">原讲义归档（63 篇）</a></nav><nav class="guide-links" aria-label="专题导航">{"".join(jumps)}</nav><section id="roadmap"><h2>课程目录</h2>{"".join(sections)}</section>'
 write(index,replace_main(src,body))
 portal=out/"index.html";s=read(portal)
 s,n=re.subn(r'(<a class="portal-card" href="agentsphere/"><strong>Agent 工程实战</strong><small>).*?(</small></a>)',lambda m:m[1]+f"{count} 讲"+m[2],s,count=1);assert n
 s=s.replace('href="agent-authorization/index.html">授权工程原目录与参考资料','href="agentsphere/archive.html">原讲义与参考资料')
 write(portal,s)
 if private:
  p=out/"knowledge-index.js"; data=json.loads(read(p).strip().removeprefix("window.PRIVATE_LEARNING_INDEX = ").removesuffix(";"))
  for x in rows:data.append({"module":"engineering","moduleTitle":"Agent 工程实战","title":core_title(x),"path":"agentsphere/"+slug(x["n"])+".html","text":plain_core(x)})
  write(p,"window.PRIVATE_LEARNING_INDEX = "+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
 else:
  p=root/"search-index.js";old=read(p)
  data=json.loads(old.strip().removeprefix("window.ADA_COURSE_INDEX = ").removesuffix(";"))
  write(root/"archive-search-index.js","window.ADA_COURSE_INDEX = "+json.dumps([x for x in data if x["path"] not in future],ensure_ascii=False,separators=(",",":"))+";\n")
  selected=[x for x in data if x["path"] in future]
  for x in rows:selected.append({"path":slug(x["n"])+".html","title":core_title(x),"kind":"精校课程","topic":GROUPS[x["group"]-1][1],"text":plain_core(x)})
  write(p,"window.ADA_COURSE_INDEX = "+json.dumps(selected,ensure_ascii=False,separators=(",",":"))+";\n")
 return count

def original_title(p):
 s=read(p);m=re.search(r"<h1[^>]*>(.*?)</h1>",s,re.S);assert m
 from html import unescape
 return " ".join(unescape(re.sub(r"<[^>]+>","",m[1])).split())
