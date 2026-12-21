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
    return ''.join(f'<link rel="stylesheet" href="{prefix}study-web/{f}.css?v=routes-1">' for f in ("base","study"))

def shell(title, body, *, site=None, page_type="lesson", search="", source_script="", action="", extra_head=""):
    prefix = "../" if site else ""
    brand = SERIES[site][0] if site else "Agent 工程学习站"
    global_link = '<a href="../">总目录</a>' if site else ""
    series_link = f'<a href="index.html">{SERIES[site][1]}</a>' if site and page_type=="lesson" else ""
    body_class = "lesson-page " + ("study-directory" if page_type!="lesson" else "study-reading")
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="theme-color" content="#f8f8f3"><meta name="referrer" content="no-referrer">{extra_head}<title>{e(title)}</title>{style(prefix)}
{source_script}<script src="{prefix}study-web/study.js?v=routes-1" defer></script></head><body class="{body_class}">
<a class="skip" href="#ui-content">跳到正文</a><header class="mast"><div><a class="brand" href="index.html">{e(brand)}</a><nav aria-label="站点导航">{global_link}{series_link}{action}</nav></div></header>
{search}{body}
<footer>Agent 工程学习站 · 公开学习资料</footer></body></html>'''

def search_ui(src, site, directory):
    scripts, dialog, action = "", "", ""
    if site == "agentsphere":
        scripts = '<script src="search-index.js" defer></script><script src="site.js" defer></script>'
        dialog = match(r'(<dialog id="ui-search".*?</dialog>)',src,"")
        if not dialog:
            dialog = ('<dialog id="ui-search" aria-labelledby="ui-search-title"><div class="search-panel"><div class="search-head"><h2 id="ui-search-title">搜索课程</h2><button type="button" id="ui-search-close">关闭</button></div><label class="sr-only" for="ui-query">搜索标题与正文</label><input type="search" id="ui-query" placeholder="搜索标题与正文"><p id="ui-search-status" role="status"></p><ol id="ui-search-results" class="search-results"></ol></div></dialog>')
        action = '<button type="button" class="search-trigger" id="ui-search-open">搜课程 <kbd>/</kbd></button>'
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
    return f'''<details class="lesson-review" id="after-class-review"><summary><span class="review-summary-text"><span class="review-heading">课后回顾</span><span class="review-meta">一道判断题 · 一道迁移题</span></span><span class="review-toggle" aria-hidden="true"></span></summary>
<div class="review-body" id="review-body" data-lesson-review><div class="review-progress" data-review-progress hidden><label for="study-progress">判断题进度</label><div class="review-progress-line"><progress id="study-progress" max="1" value="0"></progress><span data-review-count>已作答 0 / 1</span></div></div>
<noscript><p>如要在本页判分，请启用 JavaScript。</p></noscript>
<fieldset class="review-question" data-review-question data-answer="{r['answer']}"><legend><span class="review-number">01</span> 做判断</legend>
<p id="study-question">{e(r['q'])}</p><div role="group" aria-labelledby="study-question" class="review-options">{opts}</div>
<div class="review-actions" hidden><button type="button" class="button" data-review-submit>检查答案</button><button type="button" class="review-reset" data-review-reset hidden>重做</button><button type="button" class="review-advance" data-review-next="recap" hidden>做迁移题 <span aria-hidden="true">→</span></button></div>
<p class="review-result" role="status" data-review-result></p><p class="review-analysis" data-review-analysis hidden><strong>解析：</strong>{e(r['analysis'])}</p></fieldset>
<section class="review-context review-wrap" aria-labelledby="review-close-title"><h3 id="review-close-title" tabindex="-1">换个场景想一想</h3><p>{e(r['transfer'])}</p>
<details class="review-reference"><summary>想好后，再看参考说法</summary><p>{e(r['reference'])}</p></details></section></div></details>'''

def shell_lesson(p, src, site, neighbors, reviewed=None):
    title=plain(match(r'<h1[^>]*>(.*?)</h1>',src))
    crumb=match(r'<nav class="crumb"[^>]*>(.*?)</nav>',src,"")
    topic_href=match(r'href="(topic-\d+\.html)"',crumb)
    topic_title=plain(match(r'href="topic-\d+\.html">(.*?)</a>',crumb,""))
    topic=f'<span aria-hidden="true">/</span><a href="{e(topic_href)}">{e(topic_title or "专题导读")}</a>' if topic_href else ''
    article=match(r'<article class="(?:prose|post|reading lesson)"[^>]*>(.*?)</article>',src)
    is_topic=p.stem.startswith("topic-")
    if article:
        article=re.sub(r'<p class="eyebrow">.*?</p>\s*<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S) if site=="agent-authorization" else article
        article=re.sub(r'<nav class="lesson-nav"[^>]*>.*?</nav>',"",article,count=1,flags=re.S)
        if site=="agent-dev-picks":
            article=re.sub(r'^\s*(?:<p class="topic">.*?</p>\s*)?<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S)
        if is_topic:
            listing=match(r'(<ol class="lesson-list">.*?</ol>)',src,"")
            article=listing+article
    else:
        article=match(r'<main[^>]*>(.*?)</main>',src)
        article=re.sub(r'^\s*<nav>.*?</nav>',"",article,count=1,flags=re.S)
        article=re.sub(r'<h1[^>]*>.*?</h1>',"",article,count=1,flags=re.S)
        article=re.sub(r'<nav aria-label="前后篇">.*?</nav>',"",article,count=1,flags=re.S)
    if not article or not article.strip(): raise AssertionError(p)
    ids=section_ids(article)
    article, outline=normalize_headings(article,ids)
    if reviewed:
        assert "after-class-review" not in ids
        outline.append(("after-class-review","课后回顾"))
    toc=''.join(f'<a href="#{e(i)}"><span aria-hidden="true">{n:02d}</span>{e(t)}</a>' for n,(i,t) in enumerate(outline,1))
    aside=f'<nav class="lesson-toc" aria-label="本页目录"><p>本页目录</p>{toc}</nav>' if toc else ''
    n=p.stem.rsplit("-",1)[-1]
    badge=("D"+n if site=="agent-authorization" else "第 "+n+" 篇") if n.isdigit() and not is_topic else ("专题导读" if is_topic else "中文导读")
    if site=="agent-weekly" and p.stem.startswith("weekly-"): badge=p.stem.removeprefix("weekly-")
    if site=="cognitive-nightly" and p.stem.startswith("zpd-"): badge=p.stem.removeprefix("zpd-") if p.stem!="zpd-reading-guide" else "系列导读"
    short=re.sub(r'^(?:第\s*\d+\s*篇|D\d+)\s*[｜|]\s*',"",title)
    qlink='<a href="#review-body">直接做课后回顾 <span aria-hidden="true">↘</span></a>' if reviewed else ''
    old_ids=section_ids(src)
    retained=section_ids(article)|{"ui-content","main","ui-search","ui-search-title","ui-search-open","ui-search-close","ui-query","ui-search-status","ui-search-results"}
    # Preserve legacy anchors that sat outside the original prose or heading.
    keep=''.join(f'<span id="{e(x)}" class="sr-only"></span>' for x in sorted(old_ids-retained))
    prev,next_=neighbors
    tail='<a class="lesson-back" href="index.html">返回目录</a>'
    if prev: tail+=f'<a class="lesson-next" href="{e(prev)}" rel="prev"><span>上一篇</span></a>'
    if next_: tail+=f'<a class="lesson-next" href="{e(next_)}" rel="next"><span>下一篇</span></a>'
    reading=f'''<main class="lesson-layout" id="ui-content"><article class="reading lesson" id="main">{keep}
<header class="lesson-title"><p class="lesson-breadcrumb"><a href="index.html">{e(SERIES[site][1])}</a>{topic}</p><p class="lesson-edition"><span>{e(badge)}</span> {e(SERIES[site][0])}</p><h1>{e(short)}</h1>{f'<div class="lesson-quick">{qlink}</div>' if qlink else ''}</header>
<div class="study-prose">{article}</div>{review_html(reviewed) if reviewed else ''}
<nav class="lesson-end" aria-label="课程导航">{tail}</nav></article>{aside}</main>'''
    return shell(title,reading,site=site,**search_ui(src,site,False))

def index_page(p,src,site):
    title=plain(match(r'<title>(.*?)</title>',src,p.stem))
    body=match(r'<main[^>]*>(.*?)</main>',src)
    assert body,p
    if site=="agentsphere":
        body=body.replace('AGENT COURSE NOTES','Agent 工程课程',1)
        body=body.replace('<article class="prose">','<article class="prose study-prose">',1)
    return shell(title,f'<main class="study-index" id="ui-content"><span id="main" class="sr-only"></span>{body}</main>',site=site,page_type="index",**search_ui(src,site,True))

def portal(counts):
    cards=[
        ("agentsphere/","系统日读", "AgentSphere 技术日读","运行时、上下文、发布、评估，按主题逐篇推进。",f"{counts['agentsphere']} 篇"),
        ("agent-authorization/","专项课程","Agent 授权工程","跟一个 Go 模拟项目，理解任务授权、审批与撤权。",f"{counts['agent-authorization']} / 60 篇"),
        ("agent-dev-picks/","不定期精选","Agent 开发精选","公开课、工程复盘和代码阅读的中文导学。",f"{counts['agent-dev-picks']} 篇"),
        ("agent-weekly/","每周追踪","开源 Agent 产品与运行时演进周报","正式发布、运行机制与迁移取舍，另列预发布观察。",f"{counts['agent-weekly']} 期"),
        ("cognitive-nightly/","每日夜读","认知边界夜读","从熟悉的案例出发，读一篇原文，再换个场景自己判断。",f"{counts['cognitive-nightly']} 篇"),
        ("kv-cache/","专题攻略","KV Cache 工程攻略","注意力原理、三家 API、前缀复用和服务取舍。","专题参考"),
    ]
    links=''.join(f'<a class="portal-card" href="{path}"><small>{kind} · {count}</small><strong>{title}</strong><span>{description}</span></a>' for path,kind,title,description,count in cards)
    body=f'''<main class="study-index" id="ui-content"><section class="hero"><div><p class="eyebrow">工作总站 · 学习资源</p><h1>Agent 工程学习站</h1><p class="lead">按方向找到你的讲义、课后回顾和技术专题。站内练习使用模拟案例。</p></div></section><section aria-labelledby="catalog"><h2 id="catalog">课程总目录</h2><div class="portal-grid">{links}</div></section><section class="portal-routes" aria-labelledby="portal-routes"><h2 id="portal-routes">按路线学习</h2><div class="route-links"><a href="agentsphere/#专题目录">AgentSphere 专题路线</a><a href="agent-authorization/#roadmap">授权工程 60 天路线</a><a href="agent-authorization/#源头与进阶阅读">授权工程参考资料</a></div></section></main>'''
    return shell("Agent 工程学习站｜工作总站",body,page_type="index")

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
                new=new.replace('src="practice/review.js?v=study-1"','src="../study-web/study.js?v=routes-1"')
                new=new.replace('<nav aria-label="课程">','<nav aria-label="课程"><a href="../">总目录</a>')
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
