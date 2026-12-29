from pathlib import Path
from html import escape, unescape
import json, re

# The order follows dependencies, not publication dates. L = original AgentSphere,
# D = original authorization lesson. Every historical link retains its original URL.
CHAPTERS = [
 ("00","把 Agent 跑起来","先看一次请求怎么变成工具调用，再区分询问、授权和实际写入。", "L01 D01 D03 L02 L03"),
 ("01","执行内核与任务隔离","从停止条件到并行调用、计划和子任务。每次执行都要有自己的任务归属。", "L04 L05 D07 L06 L07 D04 L08"),
 ("02","上下文、记忆与证据","把模型需要的输入和长期保存的状态分开；能恢复结果，不代表获得新的权限。", "L09 L10 L11 L12 L13 L14 L15 D12"),
 ("03","工具、Skill 与身份授权","从谁发出请求，到工具能做什么、服务认可什么，再把审批限制到确定的对象和参数。", "D02 L16 D08 L17 L18 L19 D05 D06 D09 D10 D11 L20 L21 D15 D16 D18 L22"),
 ("04","长任务运行时与恢复","等待、取消、重复执行、状态恢复都可能改变执行条件。恢复前要核对当前对象与审批依据。", "L23 L24 L25 L26 L27 L28 D17"),
 ("05","发布、版本与治理","把版本、规则、验收对象和实际生效对象对齐；规则改动后重新判断能否继续执行。", "L29 D19 L30 L31 L32 L33 L34 L35"),
 ("06","评估、回归与持续进化","从可重复的故障验证出发，用真实执行证据来判断权限、结果和发布门禁是否有效。", "L36 L37 L38 D13 L39 L40 L41 D14 L42 L43 L44"),
 ("07","可信运行与生产验证","接着补审批有效期、检查与写入竞态、重试、撤权、资源隔离和生产验证。", ""),
]
def esc(x):return escape(str(x),quote=True)
def plain(x):return " ".join(unescape(re.sub(r"<[^>]+>","",x)).split())
def read(p):return p.read_text(encoding="utf-8")
def write(p,s):p.write_text(s,encoding="utf-8")
def path_for(key):
 n=int(key[1:])
 return ("agentsphere/lesson-" if key[0]=="L" else "agent-authorization/day-")+f"{n:02}.html"
def title(p):
 s=read(p)
 m=re.search(r"<h1[^>]*>(.*?)</h1>",s,re.S)
 if not m:raise AssertionError(p)
 return plain(m[1])
def ids(s):return set(re.findall(r'\bid="([^"]+)"',s))
def replace_main(src,body):
 m=re.search(r'(<main[^>]*>)(.*?)(</main>)',src,re.S)
 assert m
 remaining=ids(m[2])-ids(body)
 return src[:m.start(2)]+''.join(f'<span id="{esc(x)}" class="sr-only"></span>' for x in sorted(remaining))+body+src[m.end(2):]
def course_merge(out,private=False):
 out=Path(out)
 all_paths={str(p.relative_to(out)) for module,prefix in [("agentsphere","lesson"),("agent-authorization","day")] for p in (out/module).glob(prefix+"-*.html") if re.fullmatch(prefix+r"-\d+\.html",p.name)}
 assigned=[]
 grouped=[]
 for code,name,desc,keys in CHAPTERS:
  paths=[path_for(k) for k in keys.split() if path_for(k) in all_paths]
  if code=="07":
   paths+=sorted(all_paths-set(assigned)-set(paths),key=lambda x:(x.split("/")[0],int(re.search(r"(\d+)\.html$",x)[1])))
  assigned+=paths
  if paths:grouped.append((code,name,desc,paths))
 assert len(assigned)==len(set(assigned)) and set(assigned)==all_paths
 # Render both courses as one ordered curriculum. Each historical article appears once.
 index=out/"agentsphere/index.html"
 src=read(index)
 titles={path:title(out/path) for path in assigned}
 jumps='<nav class="guide-links" aria-label="专题导航">'+''.join(f'<a href="#topic-{code}">{esc(name)}</a>' for code,name,_,_ in grouped)+'</nav>'
 sections=[]
 for code,name,desc,paths in grouped:
  links=[]
  for path in paths:
   module,filename=path.split("/")
   n=int(re.search(r"(\d+)\.html$",filename)[1])
   label=("D" if module=="agent-authorization" else "L")+f"{n:02}"
   name_only=re.sub(r"^(?:第\s*\d+\s*篇|D\d+)[｜|]\s*","",titles[path])
   href=filename if module=="agentsphere" else "../"+path
   links.append(f'<li><a class="lesson-link" href="{href}"><span class="lesson-num">{label}</span><span class="lesson-name">{esc(name_only)}</span></a></li>')
  sections.append(f'<section class="topic-block" id="topic-{code}"><div class="topic-top"><h3>{code} · {esc(name)}</h3><span class="directory-count">{len(paths)} 篇</span></div><p>{esc(desc)}</p><ol class="lesson-list">{"".join(links)}</ol></section>')
 search=""
 if private:
  m=re.search(r'<section class="private-search".*?</section><script.*?</script><script.*?</script>',src,re.S)
  assert m
  search=m[0].replace('data-module="agentsphere"','data-module="engineering"')
 latest=max((x for x in all_paths if x.startswith("agentsphere/")),key=lambda x:int(re.search(r"(\d+)\.html$",x)[1])).split("/")[1]
 legacy='<a href="../agent-authorization/index.html">授权工程原目录</a>'
 if private:legacy+=' <a href="course-guide.html">AgentSphere 原导读</a>'
 body=f'<section class="hero"><h1>Agent 工程实战</h1><span class="directory-count">共 {len(assigned)} 篇</span></section>{search}<p>同一个 Agent，从执行、权限约束到上线与回归。按主题读旧课，每天继续一篇新课。</p><nav class="guide-links" aria-label="课程入口"><a class="secondary" href="{latest}">读最新一篇</a>{legacy}</nav>{jumps}<section id="roadmap"><h2>课程目录</h2>{"".join(sections)}</section>'
 merged=replace_main(src,body)
 merged=re.sub(r'<title>.*?</title>','<title>Agent 工程实战｜课程目录</title>',merged,count=1,flags=re.S)
 merged=re.sub(r'(<a class="brand" href="index.html">).*?(</a>)',r'\1Agent 工程实战\2',merged,count=1,flags=re.S)
 write(index,merged)
 # Keep original authorization catalog for links and supplementary materials; direct users to unified path.
 auth=out/"agent-authorization/index.html"
 s=read(auth);s=re.sub(r'(<main[^>]*>)',r'\1<p class="guide-links"><a href="../agentsphere/index.html">进入 Agent 工程实战统一课程目录</a></p>',s,count=1)
 write(auth,s)
 # Follow the curated learning order across both paths, including the original first authorization lesson.
 for i,path in enumerate(assigned):
  p=out/path
  s=read(p);prior=assigned[i-1] if i else None;following=assigned[i+1] if i+1<len(assigned) else None
  def relative(other):
   current=path.split("/")[0]
   return other.split("/")[1] if other.startswith(current+"/") else "../"+other
  links='<a class="lesson-back" href="../agentsphere/index.html">返回统一目录</a>'
  if prior:links+=f'<a class="lesson-next" href="{relative(prior)}" rel="prev">上一篇</a>'
  if following:links+=f'<a class="lesson-next" href="{relative(following)}" rel="next">下一篇</a>'
  s,n=re.subn(r'(<nav class="lesson-end"[^>]*>).*?</nav>',lambda m:m[1]+links+"</nav>",s,count=1,flags=re.S)
  assert n==1,path
  write(p,s)
 # Merge portal cards; leave original directories reachable but not as competing courses.
 portal=out/"index.html";s=read(portal)
 s,n=re.subn(r'<a class="portal-card" href="agentsphere/">.*?</a>',f'<a class="portal-card" href="agentsphere/"><strong>Agent 工程实战</strong><small>{len(assigned)} 篇</small></a>',s,count=1,flags=re.S);assert n
 s,n=re.subn(r'<a class="portal-card" href="agent-authorization/">.*?</a>','',s,count=1,flags=re.S);assert n
 s,n=re.subn(r'<div class="route-links">.*?</div>','<div class="route-links"><a href="agentsphere/#roadmap">Agent 工程实战课程路线</a><a href="agent-authorization/index.html">授权工程原目录与参考资料</a></div>',s,count=1,flags=re.S);assert n
 write(portal,s)
 if not private:
  # Search both public corpora; never use private index data.
  index=out/"agentsphere/search-index.js"
  data=json.loads(read(index).strip().removeprefix("window.ADA_COURSE_INDEX = ").removesuffix(";"))
  auth_data=json.loads(read(out/"agent-authorization/search.js").strip().removeprefix("window.lessonIndex = ").removesuffix(";"))
  texts={f"agent-authorization/day-{x['n']:02}.html":x["text"] for x in auth_data}
  topics={path:name for _,name,_,paths in grouped for path in paths}
  for x in data:
   path="agentsphere/"+x["path"]
   if path in topics:x["topic"]=topics[path]
  for path in assigned:
   if path.startswith("agent-authorization/"):
    data.append({"path":"../"+path,"title":titles[path],"kind":"技术日读","topic":topics[path],"text":texts[path]})
  write(index,"window.ADA_COURSE_INDEX = "+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
 return len(assigned)
