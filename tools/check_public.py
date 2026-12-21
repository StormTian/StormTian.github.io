"""Fail closed on private references, unexpected assets and broken local links."""
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
import re,sys

ROOT=Path(sys.argv[1] if len(sys.argv)>1 else "docs").resolve(strict=True)
HOSTS=set("""agentskills.io ai.google.dev arxiv.org aws.amazon.com clickhouse.com cs2680.seas.harvard.edu developers.openai.com docs.cloud.google.com docs.gitlab.com docs.langchain.com docs.python.org docs.stripe.com docs.temporal.io docs.vllm.ai github.com istio.io kubernetes.io modelcontextprotocol.io openfeature.dev platform.claude.com raw.githubusercontent.com self-supervised.cs.jhu.edu v1-35.docs.kubernetes.io www.anthropic.com www.lmsys.org www.rfc-editor.org""".split())
PRIVATE=re.compile(r"chatgpt\.com/(?:space|c/|share|library)|\.chatgpt\.site|\b(?:libfile_|sentinel_|appgprj_|appgdep_|page_[a-f0-9]{16})|(?:library-file|project-file|visualize):|/Users/|/workspace/|github_pat_[A-Za-z0-9_]{15,}|gh[pousr]_[A-Za-z0-9]{15,}|\bsk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:X-Amz-Signature|X-Goog-Signature)=",re.I)
PROJECTS={'kv-cache','agentsphere','agent-authorization','agent-dev-picks','agent-weekly','cognitive-nightly'}
PAGES={}
class Page(HTMLParser):
 def __init__(self):
  super().__init__()
  self.ids=set()
  self.links=[]
 def handle_starttag(self,tag,attrs):
  assert tag not in {'iframe','object','embed','form','base'},tag
  for k,v in attrs:
   assert not k.startswith('on'),k
   if k=='id' and v:self.ids.add(v)
   if k in {'href','src','poster'} and v:self.links.append((k,v))
for p in sorted(ROOT.rglob('*')):
 assert not p.is_symlink(),p
 if p.is_dir():continue
 assert p.name=='.nojekyll' or p.suffix in {'.html','.js','.css','.svg'},p
 data=p.read_text(encoding='utf-8')
 # Generic checks only. Review private identifiers before any public Git write.
 assert not PRIVATE.search(unescape(data)),p
 if p.suffix=='.html':
  doc=Page()
  doc.feed(data)
  PAGES[p]=doc
for p,doc in PAGES.items():
 for k,link in doc.links:
  u=urlsplit(link)
  if u.scheme or u.netloc:
   assert u.scheme=='https' and u.hostname in HOSTS and not u.username and k=='href',(p,link)
   # GitHub links may only refer to reviewed public upstream owners, not the account publishing this mirror.
   if u.hostname in {'github.com','raw.githubusercontent.com'}:
    assert u.path.split('/')[1].lower() in {'aaif-goose','bytedance','dbt-labs','jundot','kvcache-ai','langchain-ai','modelcontextprotocol','openai','pingdotgg','pydantic','stripe','volcengine'},(p,link)
  else:
   path=unquote(u.path)
   assert not path.startswith('/'),(p,link)
   dest=(p.parent/path).resolve() if path else p
   if dest.is_dir():dest=dest/'index.html'
   assert dest.is_relative_to(ROOT) and dest.is_file(),(p,link)
   if u.fragment and dest in PAGES:
    assert unquote(u.fragment) in PAGES[dest].ids,(p,link)
for pr in PROJECTS: assert ROOT/pr/'index.html' in PAGES,pr
assert ROOT/'index.html' in PAGES
for n in range(1,35):assert ROOT/'agentsphere'/f'lesson-{n:02}.html' in PAGES
for n in range(1,9):assert ROOT/'agent-authorization'/f'day-{n:02}.html' in PAGES
print(f'Checked {len(PAGES)} HTML pages and all public assets')
