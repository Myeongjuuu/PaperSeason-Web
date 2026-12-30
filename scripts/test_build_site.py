import re
import shutil
import tempfile
from pathlib import Path
import unittest
from build_site import build,ASSETS

class ReleaseAssets(unittest.TestCase):
    def test_asset_changes_receive_new_urls_in_both_pages(self):
        root=Path(tempfile.mkdtemp(prefix='paperseason-build-'))
        try:
            (root/'data').mkdir();(root/'data'/'x.json').write_text('{}')
            for name in ASSETS+['.nojekyll']:(root/name).write_text('initial')
            for name in ['index.html','all.html','workshops.html']:(root/name).write_text('<link href="styles.css"><script src="app.js"></script>')
            a=build(root,root/'release');html=(root/'release'/'index.html').read_text()
            self.assertIn('styles.css?v='+a['styles.css'],html)
            (root/'styles.css').write_text('changed');b=build(root,root/'release')
            self.assertNotEqual(a['styles.css'],b['styles.css']);self.assertEqual(a['app.js'],b['app.js'])
            self.assertIn('styles.css?v='+b['styles.css'],(root/'release'/'workshops.html').read_text())
        finally:
            self.assertEqual(root.resolve().parent,Path(tempfile.gettempdir()).resolve())
            self.assertTrue(root.name.startswith('paperseason-build-'))
            shutil.rmtree(root)

class Pages(unittest.TestCase):
    def test_all_page_is_the_main_page_with_workshops(self):
        import re
        root=Path(__file__).resolve().parents[1]
        def parts(name):
            html=(root/name).read_text(encoding='utf-8')
            for x in (' aria-current="page"',' selected'):html=html.replace(x,'')
            return [x for x in re.split(r'(?=<)|(?<=>)',html) if x.strip()]
        main,both=parts('index.html'),parts('all.html')
        extra=[x for x in both if x not in main]
        self.assertEqual(extra,['Paper Season — 전체 일정','<script defer src="catalog.js">','<script defer src="workshop-venues.js">','<body data-page="all">'])
        self.assertEqual([x for x in main if x not in both],['Paper Season — 연구의 다음 일정','<body data-page="conferences">'])

if __name__=='__main__':unittest.main()
