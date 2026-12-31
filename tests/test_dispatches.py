import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_site import Site
from dispatches import load


class WatchLogTests(unittest.TestCase):
    def altered(self,change):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'site').mkdir()
            data=json.loads((ROOT/'site/dispatches.json').read_text());change(data)
            (root/'site/dispatches.json').write_text(json.dumps(data))
            return load(root)

    def test_entries_need_sources_limits_and_a_valid_date(self):
        for change,message in [
            (lambda d:d['entries'][0].update(sources=[]),'missing sources'),
            (lambda d:d['entries'][0].update(unknown=''),'missing unknown'),
            (lambda d:d['entries'][0].update(evidence='rumour'),'evidence must be'),
            (lambda d:d['entries'][0].update(event_date='2999-01-01'),'in the future'),
            (lambda d:d['entries'][1].update(id=d['entries'][0]['id']),'duplicate'),
            (lambda d:d['entries'][1].update(featured=True) or d['entries'][0].update(featured=True),'exactly one'),
            (lambda d:d['entries'][0]['sources'][0].update(url='http://example.com'),'https')]:
            with self.subTest(message),self.assertRaisesRegex(ValueError,message):self.altered(change)

    def test_every_entry_is_on_the_homepage_its_own_page_and_the_feed(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'public';site=Site(ROOT,out);site.build()
            home=(out/'index.html').read_text();feed=(out/'feed.xml').read_text()
            for entry in site.entries:
                self.assertEqual(home.count(f'id="watch-{entry["id"]}"'),1)
                self.assertIn(f'href="#watch-{entry["id"]}"',home)
                route=site.dispatch_route(entry);page=(out/route/'index.html').read_text()
                for source in entry['sources']:self.assertIn(source['url'].replace('&','&amp;'),page)
                self.assertIn(route,feed)


if __name__=='__main__':unittest.main()
