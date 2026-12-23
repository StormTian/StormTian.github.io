"""Apply the same static, light reading shell after published entries are assembled."""
from html import escape, unescape
from pathlib import Path
import json
import re

SERIES = {
    "agentsphere": ("AgentSphere 技术日读", "课程目录"),
    "agent-authorization": ("Agent 授权工程", "日读目录"),
    "agent-dev-picks": ("Agent 开发精选", "文章目录"),
    "agent-weekly": ("开源 Agent 产品与运行时演进周报", "周报目录"),
    "cognitive-nightly": ("认知边界夜读", "夜读目录"),
}

def match(pattern, src, default=None):
    found = re.search(pattern, src, re.S)
    return found[1] if found else default

def plain(text):
    return " ".join(unescape(re.sub(r"<[^>]+>", "", text)).split())

def e(text):
    return escape(str(text), quote=True)

def validated_review(data):
    assert isinstance(data, dict) and set(data) == {"q","options","answer","analysis","transfer","reference"}
    for k in ("q","analysis","transfer","reference"):
        assert isinstance(data[k], str) and 1 <= len(data[k].strip()) <= 350
    opts = data["options"]
    assert isinstance(opts,list) and len(opts)==3
    assert all(isinstance(o,str) and 1<=len(o.strip())<=180 for o in opts)
    assert len({o.strip() for o in opts})==3
    assert type(data["answer"]) is int and 0<=data["answer"]<3
    return data

def style(prefix):
    return ''.join(f'<link rel="stylesheet" href="{prefix}study-web/{f}.css?v=quiet-1">' for f in ("base","study"))

def shell(title, body, *, site=None, page_type="lesson", search="", source_script="", action="", extra_head=""):
    prefix = "../" if site else ""
    brand = SERIES[site][0] if site else "Agent 工程学习站"
    global_link = '<a href="../">总目录</a>' if site else ""
    series_link = ""  # The linked section brand already returns to its directory.
    body_class = "lesson-page " + ("study-directory" if page_type!="lesson" else "study-reading")
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="theme-color" content="#f8f8f3"><meta name="referrer" content="no-referrer">{extra_head}<title>{e(title)}</title>{style(prefix)}
{source_script}<script src="{prefix}study-web/study.js?v=quiet-1" defer></script></head><body class="{body_class}">
<a class="skip" href="#ui-content">跳转到正文</a><header class="mast"><div><a class="brand" href="index.html">{e(brand)}</a><nav aria-label="站点导航">{global_link}{series_link}{action}</nav></div></header>
{search}{body}
<footer>Agent 工程学习站 · 公开学习资料</footer></body></html>'''

def search_ui(src, site, directory):
    scripts, dialog, action = "", "", ""
    if site == "agentsphere":
        scripts = '<script src="search-index.js" defer></script><script src="site.js" defer></script>'
        dialog = match(r'(<dialog id="ui-search".*?</dialog>)',src,"")
        if not dialog:
            dialog = ('<dialog id="ui-search" aria-labelledby="ui-search-title"><div class="search-panel"><div class="search-head"><h2 id="ui-search-title">搜索课程</h2><button type="button" id="ui-search-close">关闭</button></div><label class="sr-only" for="ui-query">搜索标题或正文</label><input type="search" id="ui-query" placeholder="搜索标题或正文"><p id="ui-search-status" role="status"></p><ol id="ui-search-results" class="search-results"></ol></div></dialog>')
        action = '<button type="button" class="search-trigger" id="ui-search-open">搜索课程 <kbd>/</kbd></button>'
    if site=="agent-authorization" and directory and 'id="search"' in src:
        scripts = '<script src="search.js" defer></script><script src="site.js" defer></script>'
    return dict(search=dialog, source_script=scripts, action=action)

def normalize_headings(body, keys):
    # All article headings are subordinate to the one page title. Preserve old IDs.
    n = 0
    outline = []
    def fix(m):
        nonlocal n
        n+=1
        level,attrs,label = m.groups()
        node_id = match(r'\sid="([^"]+)"',attrs)
        if not node_id:
            node_id = f"study-section-{n}"
            assert node_id not in keys
            attrs+=f' id="{node_id}"'
        if int(level) <= 2 and len(outline)<12:
            outline.append((node_id,plain(label)))
        level=max(2,int(level))
        return f'<h{level}{attrs}>{label}</h{level}>'
    return re.sub(r'<h([1-4])([^>]*)>(.*?)</h\1>',fix,body,flags=re.S), outline

def section_ids(body):
    return set(re.findall(r'\bid="([^"]+)"',body))

def review_html(r):
    r=validated_review(r)
    opts=''.join(f'<label class="review-option"><input type="radio" name="study-q-1" value="{i}"><span>{e(o)}</span></label>' for i,o in enumerate(r["options"]))
    return f'''<details class="lesson-review" id="after-class-review"><summary><span class="review-summary-text"><span class="review-heading">课后回顾</span><span class="review-meta">1 道判断题，1 道应用题</span></span><span class="review-toggle" aria-hidden="true"></span></summary>
<div class="review-body" id="review-body" data-lesson-review><div class="review-progress" data-review-progress hidden><label for="study-progress">判断题进度</label><div class="review-progress-line"><progress id="study-progress" max="1" value="0"></progress><span data-review-count>已答 0 / 1 题</span></div></div>
<noscript><p>无法在此页检查答案。启用 JavaScript 后重试。</p></noscript>
<fieldset class="review-question" data-review-question data-answer="{r['answer']}"><legend><span class="review-number">01</span> 判断题</legend>
<p id="study-question">{e(r['q'])}</p><div role="group" aria-labelledby="study-question" class="review-options">{opts}</div>
<div class="review-actions" hidden><button type="button" class="button" data-review-submit>检查答案</button><button type="button" class="review-reset" data-review-reset hidden>重做</button><button type="button" class="review-advance" data-review-next="recap" hidden>查看应用题 <span aria-hidden="true">→</span></button></div>
<p class="review-result" role="status" data-review-result></p><p class="review-analysis" data-review-analysis hidden><strong>解析：</strong>{e(r['analysis'])}</p></fieldset>
<section class="review-context review-wrap" aria-labelledby="review-close-title"><h3 id="review-close-title" tabindex="-1">应用题</h3><p>{e(r['transfer'])}</p>
<details class="review-reference"><summary>查看参考答案</summary><p>{e(r['reference'])}</p></details></section></div></details>'''

def shell_lesson(p, src, site, neighbors, reviewed=None):
    title=plain(match(r'<h1[^>]*>(.*?)</h1>',src))
    crumb=match(r'<nav class="crumb"[^>]*>(.*?)</nav>',src,"")
    topic_href=match(r'href="(topic-\d+\.html)"',crumb)
    topic_title=plain(match(r'href="topic-\d+\.html">(.*?)</a>',crumb,""))
    topic=f'<a href="{e(topic_href)}">{e(topic_title or "专题导读")}</a>' if topic_href else ''
    article=match(r'<article class="(?:prose|post|reading lesson)"[^>]*>(.*?)</article>',src)
    is_topic=p.stem.startswith("topic-")
    if article:
        article=re.sub(r'<p class="eyebrow">.*?</p>\s*<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S) if site=="agent-authorization" else article
        article=re.sub(r'<nav class="lesson-nav"[^>]*>.*?</nav>',"",article,count=1,flags=re.S)
        if site=="agent-dev-picks":
            article=re.sub(r'^\s*(?:<p class="topic">.*?</p>\s*)?<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S)
        if is_topic:
            listing=match(r'(<ol class="lesson-list">.*?</ol>)',src,"")
            # Keep the curated detailed list; only supplement links missing from that prose.
            known=set(re.findall(r'href="(lesson-\d+\.html)"',article))
            rows=[row for row in re.findall(r'<li>.*?</li>',listing,re.S)
                  if match(r'href="(lesson-\d+\.html)"',row) not in known]
            if rows:article='<ol class="lesson-list">'+''.join(rows)+'</ol>'+article
    else:
        article=match(r'<main[^>]*>(.*?)</main>',src)
        article=re.sub(r'^\s*<nav>.*?</nav>',"",article,count=1,flags=re.S)
        article=re.sub(r'<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S)
        article=re.sub(r'<nav aria-label="前后篇">.*?</nav>',"",article,count=1,flags=re.S)
    if not article or not article.strip(): raise AssertionError(p)
    # The date in a dated issue title is already visible; avoid a duplicate date row.
    article=re.sub(r'(<p class="date">)(\d{4}-\d{2}-\d{2})(</p>)',lambda m:"" if m[2] in title else m[0],article,count=1)
    ids=section_ids(article)
    article, outline=normalize_headings(article,ids)
    if reviewed:
        assert "after-class-review" not in ids
        outline.append(("after-class-review","互动自测"))
    toc=''.join(f'<a href="#{e(i)}">{e(t)}</a>' for i,t in outline)
    aside=f'<nav class="lesson-toc" aria-label="本页目录"><p>本页目录</p>{toc}</nav>' if toc else ''
    n=p.stem.rsplit("-",1)[-1]
    badge=("D"+n if site=="agent-authorization" else "第 "+n+" 篇") if n.isdigit() and not is_topic else ("专题导读" if is_topic else "中文导读")
    if site=="agent-weekly" and p.stem.startswith("weekly-"): badge=p.stem.removeprefix("weekly-")
    if site=="cognitive-nightly" and p.stem.startswith("zpd-"): badge=p.stem.removeprefix("zpd-") if p.stem!="zpd-reading-guide" else "系列导读"
    short=title
    qlink='<a href="#review-body">互动自测</a>' if reviewed else ''
    old_ids=section_ids(src)
    retained=section_ids(article)|{"ui-content","main","ui-search","ui-search-title","ui-search-open","ui-search-close","ui-query","ui-search-status","ui-search-results"}
    # Preserve legacy anchors that sat outside the original prose or heading.
    keep=''.join(f'<span id="{e(x)}" class="sr-only"></span>' for x in sorted(old_ids-retained))
    prev,next_=neighbors
    tail='<a class="lesson-back" href="index.html">返回目录</a>'
    if prev: tail+=f'<a class="lesson-next" href="{e(prev)}" rel="prev"><span>上一篇</span></a>'
    if next_: tail+=f'<a class="lesson-next" href="{e(next_)}" rel="next"><span>下一篇</span></a>'
    reading=f'''<main class="lesson-layout" id="ui-content"><article class="reading lesson" id="main">{keep}
<header class="lesson-title">{f'<p class="lesson-breadcrumb">{topic}</p>' if topic else ""}<h1>{e(short)}</h1>{f'<p class="lesson-date">{e(badge)}</p>' if re.fullmatch(r"[0-9-]{10}",badge) and badge not in short else ""}{f'<div class="lesson-quick">{qlink}</div>' if qlink else ''}</header>
<div class="study-prose">{article}</div>{review_html(reviewed) if reviewed else ''}
<nav class="lesson-end" aria-label="课程导航">{tail}</nav></article>{aside}</main>'''
    return shell(title,reading,site=site,**search_ui(src,site,False))


def quiet_index_markup(body, site):
    """Only simplify redundant presentation scaffolding, not source article content."""
    body=re.sub(r'<p class="eyebrow(?: hero-tag)?">(?!专题 \d+ · (?:已完成|连载中|待连载))[^<]*</p>', '', body)
    body=re.sub(r'<span class="hero-mono">[^<]*</span>', '', body)
    body=re.sub(r'<span class="lesson-end" aria-hidden="true">阅读</span>', '', body)
    # The first column already carries the lesson number.
    body=re.sub(r'(<span class="lesson-name">)第\s*\d+\s*篇[｜|]\s*', r'\1', body)
    body=body.replace('<span class="review-meta">展开查看分段目标</span>', '')
    body=re.sub(r'<section class="hero">(.*?)</section>', lambda m:
        '<section class="hero">'+re.sub(r'<p class="topic">[^<]*</p>','',m[1])+'</section>',body,count=1,flags=re.S)
    if site=='agentsphere':
        body=body.replace('<p class="hero-copy">按专题浏览课程，或直接搜索标题或正文。</p>','')
    if site=='agent-weekly':
        body=re.sub(r'(<h3><a href="weekly-\d{4}-\d{2}-\d{2}\.html">)开源 Agent 产品与运行时演进周报[｜|]\s*',r'\1',body)
        body=re.sub(r'(<h3><a href="weekly-(\d{4}-\d{2}-\d{2})\.html">\2</a></h3>.*?)<p class="meta"><time datetime="\2">\2</time></p>',r'\1',body,flags=re.S)
        body=body.replace('<p>本站为公开整理版：保留每期的日期和核验口径，省略私有分析和未纳入站点审核的外链。</p>','')
    return body

def quiet_kv_markup(src):
    # Keep chapter numbers as an ordered-list marker and keep learning objectives.
    src=re.sub(r'<p class="eyebrow">第 (\d+) 章</p>\s*<h3>',r'<h3><span class="chapter-number">\1</span> ',src)
    src=src.replace('<p class="eyebrow">推理工程 · 5 章专题</p>','')
    src=src.replace('<p class="kicker">交互演练 · 仅在本机运行</p>','')
    # Retain the useful chapter position once in reading pages.
    src=re.sub(r'<p class="lesson-breadcrumb"><a href="index.html#toc">KV Cache 专题</a><span aria-hidden="true">/</span> 第 \d+ 章</p>','',src)
    src=src.replace('v=routes-1','v=quiet-1')
    return src

def quiet_day_one(src):
    src=src.replace('<span>D01</span> 第 1 讲 <span class="edition-total">/ 共 60 讲</span>','D01 / 60')
    src=src.replace('<span>一篇讲义 · 两道对照题</span>','').replace('直接做课后回顾 <span aria-hidden="true">↘</span>','课后回顾')
    return src

def index_page(p,src,site):
    title=plain(match(r'<title>(.*?)</title>',src,p.stem))
    body=match(r'<main[^>]*>(.*?)</main>',src)
    assert body,p
    if p.stem=="updates":
        body=body.replace("<ol>","<ol class=\"archive-list\">",1)
    if site=="agentsphere":
        body=body.replace('AGENT COURSE NOTES','Agent 工程课程',1)
        body=body.replace('<article class="prose">','<article class="prose study-prose">',1)
        body=re.sub(r'<h1([^>]*)>(.*?)</h1>',lambda m: '<h2'+m[1]+'>'+m[2]+'</h2>' if m[2]!='AgentSphere 工程日读总目录' else m[0],body,flags=re.S)
    return shell(title,f'<main class="study-index" id="ui-content"><span id="main" class="sr-only"></span>{quiet_index_markup(body,site)}</main>',site=site,page_type="index",**search_ui(src,site,True))

def portal(counts):
    cards=[
        ("agentsphere/","系统日读", "AgentSphere 技术日读","按主题学习运行时、上下文、发布和评估。",f"{counts['agentsphere']} 篇"),
        ("agent-authorization/","专项课程","Agent 授权工程","用一个 Go 模拟项目学习任务授权、审批和撤权。",f"{counts['agent-authorization']} / 60 篇"),
        ("agent-dev-picks/","不定期精选","Agent 开发精选","公开课、工程复盘和代码阅读的中文导学。",f"{counts['agent-dev-picks']} 篇"),
        ("agent-weekly/","每周追踪","开源 Agent 产品与运行时演进周报","跟踪正式发布，分析运行机制和迁移取舍。预发布另列。",f"{counts['agent-weekly']} 期"),
        ("cognitive-nightly/","每日夜读","认知边界夜读","每晚读一篇原文，再用一个新案例检验理解。",f"{counts['cognitive-nightly']} 篇"),
        ("kv-cache/","专题攻略","KV Cache 工程攻略","注意力原理、三家 API、前缀复用和服务取舍。","5 章"),
    ]
    links=''.join(f'<a class="portal-card" href="{path}"><strong>{title}</strong><small>{count}</small></a>' for path,kind,title,description,count in cards)
    body=f'''<main class="study-index" id="ui-content"><section class="hero portal-heading"><h1>Agent 工程学习站</h1></section><section aria-labelledby="catalog"><h2 id="catalog" class="sr-only">课程总目录</h2><div class="portal-grid">{links}</div></section><section class="portal-routes" aria-labelledby="portal-routes"><h2 id="portal-routes">按路线学习</h2><div class="route-links"><a href="agentsphere/#专题目录">AgentSphere 专题路线</a><a href="agent-authorization/#roadmap">授权工程 60 天路线</a><a href="agent-authorization/#源头与进阶阅读">授权工程参考资料</a></div></section></main>'''
    return shell("Agent 工程学习站｜工作总站",body,page_type="index")



def compact_lesson_frontmatter(src):
    """Consolidate imported lesson navigation; preserve source and substantive prose."""
    header=match(r'<header class="lesson-title">(.*?)</header>',src,"")
    if not header:return src
    start=match(r'<div class="study-prose">\s*<p>(.*?)</p>',src)
    # Only a navigation-only paragraph, with known local destinations, is removable.
    if start and re.search(r'<title>第\s*\d+\s*篇[｜|]',src) and 'AgentSphere 技术日读</a>' in src:
        anchors=re.findall(r'<a href="([^"]+)">(.*?)</a>',start,re.S)
        remainder=re.sub(r'<a href="[^"]+">.*?</a>','',start,flags=re.S).replace('·','').strip()
        allowed=r'(?:\.\./agentsphere/)?(?:index|course-guide|topic-\d+|lesson-\d+)\.html'
        if anchors and not remainder and all(re.fullmatch(allowed,h) for h,_ in anchors):
            topic_link=next((f'<a href="{h}">{label}</a>' for h,label in anchors if re.search(r'topic-\d+\.html$',h)),'')
            guide_link=next((f'<a href="{h}">课程导读</a>' for h,_ in anchors if h.endswith('course-guide.html')),'')
            # Previous and directory links are present in the shared footer and mast.
            src=re.sub(r'(<div class="study-prose">)\s*<p>'+re.escape(start)+r'</p>',r'\1',src,count=1)
            info=match(r'<div class="study-prose">\s*<p>(.*?)</p>',src)
            date=''
            recap=''
            if info:
                text=plain(info)
                m=re.search(r'(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日$',text)
                if m and re.fullmatch(r'专题\s*\d+[^。！？]*',text) and ('讲' in text or '篇' in text):
                    date=f'{int(m[1]):04d}-{int(m[2]):02d}-{int(m[3]):02d}'
                    recap='专题复盘' if '专题复盘' in text else ''
                    src=re.sub(r'(<div class="study-prose">)\s*<p>'+re.escape(info)+r'</p>',r'\1',src,count=1)
            # Keep the old guide and topic as real links in one compact line, date once.
            line=' · '.join(x for x in [topic_link,guide_link] if x)
            if recap:line+=(' · ' if line else '')+recap
            if date and date not in header:line+=(' · ' if line else '')+date
            new_header=re.sub(r'<p class="lesson-breadcrumb">.*?</p>','',header,count=1,flags=re.S) if topic_link else header
            if line:new_header=re.sub(r'(</h1>)',lambda m:m[1]+f'<p class="lesson-context">{line}</p>',new_header,count=1)
            src=src.replace('<header class="lesson-title">'+header+'</header>','<header class="lesson-title">'+new_header+'</header>',1)
            header=new_header
    # Publication date belongs in the header, not an extra paragraph before the article.
    date=match(r'<div class="study-prose">\s*<p class="date">(\d{4}-\d{2}-\d{2})</p>',src)
    if date:
        src=re.sub(r'(<div class="study-prose">)\s*<p class="date">'+re.escape(date)+r'</p>',r'\1',src,count=1)
        if date not in header:
            new_header=re.sub(r'(</h1>)',lambda m:m[1]+f'<p class="lesson-date">{date}</p>',header,count=1)
            src=src.replace('<header class="lesson-title">'+header+'</header>','<header class="lesson-title">'+new_header+'</header>',1)
    return src

def refine_page(src):
    """Polish navigation and affordances in generated UI, keeping article text and controls."""
    src=compact_lesson_frontmatter(src)
    src=src.replace('v=quiet-1','v=quiet-3').replace('v=quiet-2','v=quiet-3').replace('v=routes-1','v=quiet-3')
    # A real title/date in the header should not be repeated by the generated date row.
    header=match(r'<header class="lesson-title">(.*?)</header>',src,"")
    date=match(r'<p class="lesson-date">([^<]+)</p>',header)
    if date:
        src=src.replace('<div class="study-prose"><p class="date">'+date+'</p>','<div class="study-prose">',1)
    # Preserve source navigation: use the single existing outline for desktop and a native
    # collapsed outline on narrow screens, without duplicate IDs or a second desktop nav.
    toc=match(r'<nav class="lesson-toc"[^>]*>(.*?)</nav>',src)
    if toc and header:
        links=re.sub(r'^\s*<p>本页目录</p>','',toc,count=1)
        links=re.sub(r'<span aria-hidden="true">\d+</span>','',links)
        mobile='<details class="mobile-toc"><summary>本页目录</summary><nav aria-label="本页目录">'+links+'</nav></details>'
        src=src.replace('<header class="lesson-title">'+header+'</header>','<header class="lesson-title">'+header+'</header>'+mobile,1)
    # Duplicate generic quiz labels do not convey extra information; keep real multi-question count.
    src=src.replace('<span class="review-meta">1 道判断题，1 道应用题</span>','')
    src=src.replace('<label for="study-progress">判断题进度</label>','<label class="sr-only" for="study-progress">判断题进度</label>')
    src=src.replace('<label for="study-progress">答题进度</label>','<label class="sr-only" for="study-progress">答题进度</label>')
    src=src.replace('<span aria-hidden="true">→</span>','')
    # Single question number is ornamental; leave types and all numbered multi-question exercises.
    src=src.replace('<legend><span class="review-number">01</span> 判断题</legend>','<legend>判断题</legend>')
    src=src.replace('<span class="review-meta">展开查看分段目标</span>','')
    src=src.replace('<label for="search">搜索已发布日读</label><input id="search" type="search" placeholder="例如：审批、撤权">','<label class="sr-only" for="search">搜索已发布日读</label><input id="search" type="search" placeholder="搜索日读：审批、撤权…">')
    # Index route headings only: combine the route number with title, actual status stays visible.
    def route(m):
        n,status,attrs,title=m.groups()
        return f'<h3{attrs}><span class="chapter-number">{n}</span> {title}</h3><span class="route-status">{status}</span>'
    src=re.sub(r'<p class="eyebrow">专题 (\d+) · (已完成|连载中|待连载)</p><h3([^>]*)>(.*?)</h3>',route,src,flags=re.S)
    # A bare decorative callout emoji does not belong between heading and example.
    src=re.sub(r'(<div class="(?:note|tip)">\s*<div class="title">\s*<p>提示</p>\s*</div>)\s*<p>[🧭💡📌]</p>',r'\1',src)
    # Compact page footer; audience remains explicit, not a second brand label.
    src=src.replace('<footer>Agent 工程学习站 · 公开学习资料</footer>','<footer>公开学习资料</footer>')
    src=src.replace('<footer>个人知识站 · 仅本人可读</footer>','<footer>仅本人可读</footer>')
    return src

def apply_layout(out, editorial, dynamic=None):
    p=editorial/"study-reviews.json"
    curated=json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    assert set(curated)<=set(SERIES)
    for records in curated.values():
        for r in records.values(): validated_review(r)
    counts={}
    for site in SERIES:
        dest=out/site
        pages=sorted(dest.glob("*.html"))
        article_pages=[f for f in pages if f.stem not in {"index","updates"} and not f.stem.startswith("topic-") and not (site=="cognitive-nightly" and f.stem=="zpd-reading-guide")]
        if site not in {"agent-dev-picks","agent-weekly","cognitive-nightly"}:
            article_pages.sort(key=lambda f:int(f.stem.split("-")[-1]))
        names=[f.name for f in article_pages]
        counts[site]=len(article_pages)
        assert set(curated.get(site,{}))<=set(f.stem for f in article_pages)
        for f in pages:
            src=f.read_text(encoding="utf-8")
            if site=="agent-authorization" and f.stem=="day-01":
                new=src.replace('<link rel="stylesheet" href="site.css"><link rel="stylesheet" href="practice/review.css?v=study-1">',style("../"))
                new=new.replace('src="practice/review.js?v=study-1"','src="../study-web/study.js?v=quiet-1"')
                new=new.replace('<nav aria-label="课程">','<nav aria-label="课程"><a href="../">总目录</a>')
                new=quiet_day_one(new)
                assert "study-web" in new
            elif f.stem in {"index","updates"}:
                new=index_page(f,src,site)
            else:
                i=names.index(f.name) if f.name in names else -1
                nav=(names[i-1] if i>0 else None,names[i+1] if i>=0 and i+1<len(names) else None)
                r=(dynamic or {}).get(site,{}).get(f.stem) or curated.get(site,{}).get(f.stem)
                new=shell_lesson(f,src,site,nav,r)
            f.write_text(new,encoding="utf-8")
    (out/"index.html").write_text(portal(counts),encoding="utf-8")
    for f in (out/"kv-cache").glob("*.html"):
        f.write_text(quiet_kv_markup(f.read_text(encoding="utf-8")),encoding="utf-8")

    for f in out.rglob("*.html"):
        f.write_text(refine_page(f.read_text(encoding="utf-8")),encoding="utf-8")
