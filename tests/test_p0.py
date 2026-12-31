"""python tests/test_p0.py — Playwright + Chromium，使用隔离存储和本地 dist。"""
import json
import os
import shutil
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


def find_chromium():
    """CI 用 chromium；本机（含 Windows）回退到系统 Chrome，避免依赖已下载的 Playwright 浏览器。"""
    exe = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('chrome')
    if exe:
        return exe
    for path in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                 r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'):
        if os.path.isfile(path):
            return path
    return None

DIST = Path(__file__).resolve().parents[1] / 'dist'
KEYS = ['math_atlas_complete_prog', 'junior_math_atlas_prog', 'senior_math_atlas_progress_v1']
SET = """(id, value) => {
  const el = document.querySelector('#r-' + id);
  el.value = value;
  el.dispatchEvent(new Event('input'));
}"""


class BrowserCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=find_chromium())

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self.errors = []
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.route('**/*', lambda r: r.fulfill(path=DIST / r.request.url.split('/')[-1])
                        if r.request.url.endswith('.html') else r.abort())

    def tearDown(self):
        self.context.close()
        self.assertFalse(self.errors)

    def open(self, stage, topic=''):
        url = 'https://atlas.test/' + stage + '.html' + ('#open=' + topic if topic else '')
        self.page.goto(url)
        if topic and self.page.evaluate('() => location.hash').startswith('#open='):
            # 同一文档只改 hash 的导航不会重跑 k12_runtime 的 readHash（#open= 不会被消费），
            # 详情页打不开；强制重载一次，让页面在 load 时按初始 hash 路由。
            self.page.reload()
        if topic and stage != 'senior':
            self.page.wait_for_selector('#lab-out', state='attached', timeout=5000)


class Atlas(BrowserCase):
    def test_tree(self):
        self.open('primary', 'm1-07-09-tree-planting')
        rows = self.page.evaluate("""() => {
          const set = SET_RANGE;
          let rows = [];
          for (const k of document.querySelectorAll('[data-trk]')) {
            k.click();
            for (const g of document.querySelectorAll('[data-trg]')) {
              g.click();
              for (let l=20; l<=80; l+=10) {
                set('trl',l);
                rows.push([k.dataset.trk,l,+g.dataset.trg,document.querySelector('#lab-out').textContent]);
              }
            }
          }
          return rows;
        }""".replace('SET_RANGE', SET))
        self.assertEqual(len(rows), 84)
        for kind, length, gap, text in rows:
            count, rem = divmod(length, gap)
            if rem:
                self.assertIn('不能', text)
                self.assertNotIn('段数 =', text)
            else:
                self.assertIn(f'{count} 段', text)
                self.assertIn(str(count + {'both': 1, 'none': -1}.get(kind, 0)) + ' 棵', text)

    def test_parabola(self):
        self.open('junior', 'm1-02-04-discriminant-vieta')
        result = self.page.evaluate("""() => {
          const set = SET_RANGE;
          let n=0;
          for (let a=1;a<=3;a++) for (let b=-6;b<=6;b++) for (let c=-4;c<=6;c++) {
            set('da',a); set('db',b); set('dc',c);
            const path = document.querySelector('#lab-svg path');
            const d = path.getAttribute('d');
            if (!/^M[^A-Za-z]+Q[^A-Za-z]+$/.test(d)) return d;
            const [x0,y0,x1,y1,x2,y2] = d.slice(1).split(/[, Q]+/).map(Number);
            for (let i=0;i<=36;i++) {
              const t=i/36, u=1-t;
              const x=(u*u*x0+2*u*t*x1+t*t*x2-320)/26;
              const y=(135-u*u*y0-2*u*t*y1-t*t*y2)/26;
              if (!(Math.abs(y-(a*x*x+b*x+c))<1e-8 && Math.abs(x-(18*t-9))<1e-8))
                return [a,b,c,d];
            }
            n++;
          }
          return n;
        }""".replace('SET_RANGE', SET))
        self.assertEqual(result, 429)

    def test_linear(self):
        self.open('junior', 'm1-03-02-linear-function')
        for k, b, expected in [(0, 0, '重合'), (0, 1, '平行'), (2, 1, '(-0.50, 0)')]:
            self.page.evaluate("() => {const set=" + SET + f";set('lk',{k});set('lb',{b});}}")
            self.assertIn(expected, self.page.locator('#lab-out').inner_text())

    def upload(self, obj, selector='#prog-import-input'):
        self.page.evaluate("""() => {
          window.loaded = false;
          const read = FileReader.prototype.readAsText;
          FileReader.prototype.readAsText = function(file) {
            this.addEventListener('loadend', () => window.loaded = true);
            FileReader.prototype.readAsText = read;
            read.call(this,file);
          };
        }""")
        self.page.locator(selector).set_input_files(dict(
            name='progress.json', mimeType='application/json', buffer=json.dumps(obj).encode()))
        self.page.wait_for_function('window.loaded', timeout=3000)

    def snapshot(self):
        return self.page.evaluate('keys => keys.map(k => localStorage.getItem(k))', KEYS)

    def test_restore(self):
        self.open('index')
        self.page.evaluate("""keys => {
          localStorage.setItem(keys[0], '{"m1-01-01-number-classify":"review"}');
          localStorage.setItem(keys[1], '{"m1-03-02-linear-function":"mastered"}');
        }""", KEYS)
        before = self.snapshot()
        with self.page.expect_download() as download:
            self.page.locator('#prog-export-btn').click()
        saved = json.loads(download.value.path().read_text())
        data = dict(p={}, j={}, s={'hs-00': 'review'})
        valid = dict(version=1, progress=data)
        self.page.on('dialog', lambda dialog: dialog.accept() if self.accept else dialog.dismiss())
        self.accept = True
        for invalid in [{'progress': {'j': []}}, dict(valid, version=2),
                        dict(version=1, progress={'p': {}})] + [
                dict(valid, progress=dict(data, j=v)) for v in
                [[], None, {'unknown': 'mastered'}, {'m1-03-02-linear-function': 'bad'}]]:
            self.upload(invalid)
            self.assertEqual(self.snapshot(), before)
        self.accept = False
        self.upload(valid)
        self.assertEqual(self.snapshot(), before)
        self.accept = True
        self.page.evaluate("""key => {
          const save = Storage.prototype.setItem;
          Storage.prototype.setItem = function(k,v) {
            if (k===key) { Storage.prototype.setItem=save; throw new Error('quota'); }
            save.call(this,k,v);
          };
        }""", KEYS[2])
        self.upload(valid)
        self.assertEqual(self.snapshot(), before)
        self.upload(valid)
        self.assertEqual(list(map(json.loads, self.snapshot())), list(data.values()))
        self.upload(saved)
        self.assertEqual(self.snapshot(), before[:2] + ['{}'])

    def test_restore_undo_and_export_failure(self):
        self.open('index')
        self.page.evaluate("(key) => localStorage.setItem(key, 'damaged')", KEYS[2])
        self.page.locator('#prog-export-btn').click()
        self.page.get_by_text('有进度无法读取，未生成备份').wait_for()
        self.page.on('dialog', lambda dialog: dialog.accept())
        self.upload(dict(version=1, progress=dict(p={}, j={}, s={'hs-30': 'review'})))
        self.page.locator('#review-list a').filter(has_text='导数的概念与运算').wait_for(state='attached')
        self.page.locator('#prog-undo-btn').click()
        self.assertEqual(self.snapshot(), [None, None, 'damaged'])

    def test_progress_sync_between_tabs(self):
        first = 'm1-01-01-number-classify'
        second = 'm1-06-08-add-sub-10000-written'
        self.open('primary')
        other = self.page.context.new_page()
        try:
            other.route('https://atlas.test/primary.html',
                        lambda route: route.fulfill(path=DIST / 'primary.html'))
            other.goto('https://atlas.test/primary.html')
            self.page.evaluate("(id) => setNodeState(id, 'mastered')", first)
            other.wait_for_function("(id) => STATE.progress[id] === 'mastered'", arg=first)
            other.evaluate("(id) => setNodeState(id, 'review')", second)
            self.page.wait_for_function("(id) => STATE.progress[id] === 'review'", arg=second)
            self.assertEqual(json.loads(self.snapshot()[0]),
                             {first: 'mastered', second: 'review'})
        finally:
            other.close()

    def test_senior_progress(self):
        self.page.add_init_script("localStorage.setItem('senior_math_atlas_progress_v1', 'damaged')")
        self.open('senior', 'hs-30')
        self.assertEqual(self.page.locator('#prog-cnt').text_content(), '0/38')
        self.page.locator('#detail-state-btns [data-st="mastered"]').click()
        self.page.get_by_text('未能保存进度', exact=False).wait_for()
        self.assertEqual(self.snapshot()[2], 'damaged')
        self.page.evaluate("(key) => localStorage.setItem(key, JSON.stringify({'hs-48':'mastered'}))", KEYS[2])
        self.page.locator('#detail-state-btns [data-st="mastered"]').click()
        self.assertEqual(self.page.locator('#prog-cnt').text_content(), '1/38')
        self.page.get_by_role('button', name='撤销', exact=True).click()
        self.assertEqual(self.page.locator('#prog-cnt').text_content(), '0/38')
        self.assertEqual(json.loads(self.snapshot()[2]), {'hs-48': 'mastered'})

    def test_stage_restore(self):
        self.page.on('dialog', lambda dialog: dialog.accept())
        for i, (stage, topic) in enumerate([('primary', 'm1-07-09-tree-planting'),
                                            ('junior', 'm1-03-02-linear-function')]):
            self.open(stage)
            valid = dict(app=stage + '-math-atlas-complete', progress={topic: 'review'})
            self.upload(valid, '#import-file-input')
            before = self.snapshot()
            self.assertEqual(json.loads(before[i]), valid['progress'])
            for bad in [[], {}, dict(valid, progress=[]), dict(valid, app='other')]:
                self.upload(bad, '#import-file-input')
                self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
