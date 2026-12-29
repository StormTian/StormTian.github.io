"""Exercise the real assembler with temporary, never published editorial records."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class PublicNavigation(unittest.TestCase):
    def test_new_content_is_in_main_navigation_and_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            queue = tmp / "editorial"
            out = tmp / "site"
            for site, slug, title, date in [
                ("agent-authorization", "day-09", "Fixture & <Nine>", "2026-12-19"),
                ("agent-authorization", "day-10", "Fixture Ten", "2026-12-20"),
                ("agentsphere", "lesson-35", "Fixture Thirty-five", "2026-12-19"),
                ("agentsphere", "lesson-36", "Fixture Thirty-six", "2026-12-20"),
                ("agent-dev-picks", "fixture-new", "Fixture New", "2026-12-20"),
                ("agent-dev-picks", "fixture-older", "Fixture Older", "2026-12-01"),
            ]:
                folder = queue / site
                folder.mkdir(parents=True, exist_ok=True)
                (folder / (slug + ".json")).write_text(json.dumps({
                    "slug": slug, "title": title, "date": date,
                    "summary": "Synthetic navigation fixture.",
                    "html": "<p>samplebody" + slug.replace("-", "") + "</p>",
                }), encoding="utf-8")
            subprocess.run([sys.executable, ROOT / "tools/assemble_public.py", ROOT / "docs", queue, out], check=True)
            subprocess.run([sys.executable, ROOT / "tools/check_public.py", out], check=True)
            def read(relative):
                return (out / relative).read_text(encoding="utf-8")
            auth = read("agent-authorization/index.html")
            self.assertIn('href="day-10.html">读最新一篇', auth)
            self.assertIn('10 / 60 篇', auth)
            self.assertIn('data-lesson="9"><a href="day-09.html">Fixture &amp; &lt;Nine&gt;', auth)
            self.assertIn("samplebodyday09", read("agent-authorization/search.js"))
            self.assertIn('href="../agentsphere/lesson-17.html" rel="next"', read("agent-authorization/day-08.html"))
            self.assertIn('href="day-06.html" rel="prev"', read("agent-authorization/day-09.html"))
            self.assertIn('href="day-10.html" rel="next"', read("agent-authorization/day-09.html"))
            home = read("agentsphere/index.html")
            self.assertIn("共 46 篇", home)
            self.assertIn('href="lesson-36.html">读最新一篇', home)
            self.assertIn('class="lesson-link" href="lesson-35.html"', home)
            self.assertIn("samplebodylesson35", read("agentsphere/search-index.js"))
            self.assertIn("samplebodyday09", read("agentsphere/search-index.js"))
            self.assertIn('class="lesson-link" href="../agent-authorization/day-09.html"', home)
            self.assertIn('返回统一目录', read("agent-authorization/day-09.html"))
            self.assertIn('href="lesson-35.html" rel="next"', read("agentsphere/lesson-34.html"))
            self.assertIn('href="lesson-34.html" rel="prev"', read("agentsphere/lesson-35.html"))
            picks = read("agent-dev-picks/index.html")
            self.assertLess(picks.index('href="fixture-new.html"'), picks.index('href="jhu-kv-cache-parity.html"'))
            self.assertLess(picks.index('href="jhu-kv-cache-parity.html"'), picks.index('href="fixture-older.html"'))
            for site in ("agent-authorization", "agentsphere", "agent-dev-picks"):
                self.assertIn("更新索引", read(site + "/updates.html"))

    def test_empty_queue_preserves_routes_and_applies_quiet_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            docs = ROOT / "docs"
            subprocess.run([sys.executable, ROOT / "tools/assemble_public.py", docs, Path(tmp) / "empty", out], check=True)
            def routes(root):
                return {p.relative_to(root) for p in root.rglob("*.html")}
            self.assertEqual(routes(docs), routes(out))
            for site in ("agent-authorization", "agentsphere", "agent-dev-picks", "kv-cache"):
                filename = Path(site) / "index.html"
                transformed = (out / filename).read_text()
                self.assertIn("quiet-3", transformed)
                self.assertNotIn('class="hero-mono"', transformed)
            portal = (out / "index.html").read_text()
            self.assertEqual(portal.count('class="portal-card"'), 5)
            self.assertNotIn("系统日读 ·", portal)
            self.assertNotIn("按主题查找讲义和专题", portal)
            lessons = (out / "agentsphere/index.html").read_text()
            self.assertNotIn('aria-hidden="true">阅读</span>', lessons)
            self.assertIn('href="#topic-01"', lessons)
            # Negative control: untransformed source does not have the quiet layout marker.
            self.assertNotIn("quiet-3", (docs / "agentsphere/index.html").read_text())
            for f in out.rglob("*.html"):
                page = f.read_text()
                if '<nav class="lesson-toc"' in page:
                    self.assertEqual(page.count('<details class="mobile-toc">'), 1, str(f))
                    self.assertNotIn('v=quiet-1',page)
            for name in ("lab.js", "style.css"):
                self.assertEqual((out / "kv-cache" / name).read_bytes(), (docs / "kv-cache" / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
