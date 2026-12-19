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
            self.assertIn('href="day-09.html" rel="next"', read("agent-authorization/day-08.html"))
            self.assertIn('href="day-08.html" rel="prev"', read("agent-authorization/day-09.html"))
            self.assertIn('href="day-10.html" rel="next"', read("agent-authorization/day-09.html"))
            home = read("agentsphere/index.html")
            self.assertIn("共 36 篇", home)
            self.assertIn('href="lesson-36.html">读最新一篇', home)
            self.assertIn('class="lesson-link" href="lesson-35.html"', home)
            self.assertIn("samplebodylesson35", read("agentsphere/search-index.js"))
            self.assertIn('href="lesson-35.html" rel="next"', read("agentsphere/lesson-34.html"))
            self.assertIn('href="lesson-34.html" rel="prev"', read("agentsphere/lesson-35.html"))
            picks = read("agent-dev-picks/index.html")
            self.assertLess(picks.index('href="fixture-new.html"'), picks.index('href="jhu-kv-cache-parity.html"'))
            self.assertLess(picks.index('href="jhu-kv-cache-parity.html"'), picks.index('href="fixture-older.html"'))
            for site in ("agent-authorization", "agentsphere", "agent-dev-picks"):
                self.assertIn("更新索引", read(site + "/updates.html"))

    def test_empty_queue_leaves_baseline_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            subprocess.run([sys.executable, ROOT / "tools/assemble_public.py", ROOT / "docs", Path(tmp) / "empty", out], check=True)
            for site in ("agent-authorization", "agentsphere", "agent-dev-picks", "kv-cache"):
                filename = Path(site) / "index.html"
                self.assertEqual((out / filename).read_bytes(), (ROOT / "docs" / filename).read_bytes())


if __name__ == "__main__":
    unittest.main()
