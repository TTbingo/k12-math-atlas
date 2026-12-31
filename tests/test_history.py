"""数学文明史：数据约束与浏览器回归（运行 python -m unittest discover -s tests -v）。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build'))
import build
import test_p0


class HistoryData(unittest.TestCase):
    def test_schema_links_and_labels(self):
        k12 = build.load_k12()
        history = build.load_history(k12)
        self.assertEqual({x['name'] for x in history['labels']},
                         {'史料记载', '学术研究', '传说轶事', '情境改编'})
        self.assertGreaterEqual(len(history['people']), 3)
        self.assertEqual(history['stories'][0]['id'], 'circle')
        self.assertEqual({s['id'] for s in history['stories']},
                         {'circle', 'island', 'triangle', 'prize', 'tangent', 'nightingale',
                          'zero', 'algebra', 'sphere', 'coords',
                          'primes', 'logarithm', 'complex', 'normal', 'fibonacci', 'ellipse'})
        self.assertEqual(len(history['people']), 37)
        self.assertEqual(len(history['sources']), 90)
        self.assertEqual(len([s for s in history['stories'] if s.get('data')]), 1)
        self.assertEqual(len([s for s in history['stories'] if s.get('hooks')]), 16)
        self.assertEqual(sum(len(s['hooks']) for s in history['stories']), 33)
        self.assertEqual({p['id'] for p in history['people']} & {
            'johann-heinrich-lambert', 'euclid', 'jacob-bernoulli', 'rene-descartes'},
            {'johann-heinrich-lambert', 'euclid', 'jacob-bernoulli', 'rene-descartes'})
        self.assertEqual(set(history['stories'][0]['grades']), {'p', 'j', 's'})
        # 史实来源与教学模拟必须分开标注。
        kinds = {s['id']: s['kind'] for s in history['sources']}
        self.assertEqual(kinds['liu-jiuzhang'], '史料记载')
        self.assertEqual(kinds['mac-liu-hui'], '学术研究')
        self.assertEqual(kinds['modern-sim'], '情境改编')
        # D 系列嵌入补点：新增 4 位人物与 11 条史料
        people_ids = {p['id'] for p in history['people']}
        for pid in ('george-berkeley', 'william-playfair', 'li-ye', 'zhu-shijie'):
            self.assertIn(pid, people_ids)
        self.assertEqual(kinds['bernoulli-ars-conjectandi'], '史料记载')
        self.assertEqual(kinds['the-analyst-1734'], '史料记载')
        self.assertEqual(kinds['playfair-atlas'], '史料记载')
        self.assertEqual(kinds['playfair-breviary'], '史料记载')
        self.assertEqual(kinds['li-ye-ceyuan-haijing'], '史料记载')
        self.assertEqual(kinds['zhu-shijie-siyuan-yujian'], '史料记载')
        self.assertEqual(kinds['kepler-stereometria'], '史料记载')
        self.assertEqual(kinds['mac-zero'], '学术研究')
        # 故事 UI 与三学段实验讲解都在 history.json 内，JS 不再维护第二份文案
        for st in history['stories']:
            self.assertIn('glyph', st['ui'])
            self.assertEqual(set(st['ui']['labExplain']), {'p', 'j', 's'})
        index = build.history_search_index(history)
        self.assertEqual({x['kind'] for x in index}, {'故事', '人物', '史料'})
        # 时间轴按年代升序，「今天」收尾；A1–A6 新增条目不能插错位置
        by_id = {st['id']: st for st in history['stories']}
        for st in history['stories']:
            self.assertEqual(st['timeline'][-1]['when'], '今天', st['id'])
        cw = [t['when'] for t in by_id['circle']['timeline']]
        self.assertLess(cw.index('公元 5 世纪'), cw.index('1761 年'))
        self.assertEqual(by_id['island']['timeline'][0]['when'], '约公元前 300 年')
        pw = [t['when'] for t in by_id['prize']['timeline']]
        self.assertLess(pw.index('1713 年'), pw.index('2009 年'))
        tw = [t['when'] for t in by_id['tangent']['timeline']]
        self.assertLess(tw.index('1637 年'), tw.index('1669 — 1676 年'))
        zw = [t['when'] for t in by_id['zero']['timeline']]
        self.assertLess(zw.index('628 年'), zw.index('约 825 年'))
        aw = [t['when'] for t in by_id['algebra']['timeline']]
        self.assertLess(aw.index('约公元前 1650 年'), aw.index('263 年'))
        sw = [t['when'] for t in by_id['sphere']['timeline']]
        self.assertLess(sw.index('1635 年'), sw.index('1906 年'))
        cw2 = [t['when'] for t in by_id['coords']['timeline']]
        self.assertLess(cw2.index('1637 年'), cw2.index('1748 年'))
        # C11–C16 六则：时间轴必须按年代升序
        for sid in ('primes', 'logarithm', 'complex', 'normal', 'fibonacci', 'ellipse'):
            self.assertEqual(set(by_id[sid]['grades']), {'p', 'j', 's'}, sid)
        ptw = [t['when'] for t in by_id['primes']['timeline']]
        self.assertLess(ptw.index('约公元前 300 年'), ptw.index('1896 年'))
        lgw = [t['when'] for t in by_id['logarithm']['timeline']]
        self.assertLess(lgw.index('1614 年'), lgw.index('1624 年'))
        self.assertLess(lgw.index('1624 年'), lgw.index('1748 年'))
        cxw = [t['when'] for t in by_id['complex']['timeline']]
        self.assertLess(cxw.index('1545 年'), cxw.index('1572 年'))
        self.assertLess(cxw.index('1572 年'), cxw.index('1777 年'))
        self.assertLess(cxw.index('1777 年'), cxw.index('1831 年'))
        nmw = [t['when'] for t in by_id['normal']['timeline']]
        self.assertLess(nmw.index('1718 年'), nmw.index('1809 年'))
        self.assertLess(nmw.index('1809 年'), nmw.index('1870 年代'))
        fbw = [t['when'] for t in by_id['fibonacci']['timeline']]
        self.assertLess(fbw.index('约公元前 300 年'), fbw.index('1202 年'))
        elw = [t['when'] for t in by_id['ellipse']['timeline']]
        self.assertLess(elw.index('约公元前 200 年'), elw.index('1609 年'))
        self.assertLess(elw.index('1609 年'), elw.index('1687 年'))
        # D 系列嵌入补点：六则故事的新时间轴必须落在正确年代位置
        self.assertEqual(next(t for t in by_id['prize']['timeline']
                              if t['when'] == '1713 年')['source'], 'bernoulli-ars-conjectandi')
        self.assertLess(tw.index('1684 年'), tw.index('1734 年'))
        self.assertLess(tw.index('1734 年'), tw.index('2013 年'))
        ngw = [t['when'] for t in by_id['nightingale']['timeline']]
        self.assertLess(ngw.index('1786 年'), ngw.index('1801 年'))
        self.assertLess(ngw.index('1801 年'), ngw.index('1854 年 11 月'))
        self.assertLess(zw.index('628 年'), zw.index('12 世纪'))
        self.assertLess(zw.index('12 世纪'), zw.index('中世纪晚期'))
        self.assertLess(aw.index('约 820 年'), aw.index('1248 年'))
        self.assertLess(aw.index('1248 年'), aw.index('1303 年'))
        self.assertLess(sw.index('约 5 — 6 世纪'), sw.index('1615 年'))
        self.assertLess(sw.index('1615 年'), sw.index('1635 年'))
        self.assertIn('george-berkeley', by_id['tangent']['people'])
        self.assertIn('william-playfair', by_id['nightingale']['people'])
        self.assertIn('li-ye', by_id['algebra']['people'])
        self.assertIn('zhu-shijie', by_id['algebra']['people'])
        self.assertIn('kepler', by_id['sphere']['people'])

        # 教学相遇点由 history.json 的 story.hooks 数据驱动，运行时不再硬编码
        hooks = build.history_hooks(history)
        self.assertEqual(set(hooks), {
            'p:m2-01-11-circle-circumference-and-area',
            'j:m2-05-02-similar-triangles',
            'p:m4-03-02-permutation-and-set-overlap',
            'j:m3-02-02-probability-methods',
            's:hs-30',
            'p:m3-02-01-bar-and-line-chart',
            'j:m1-01-01-real-numbers',
            'j:m2-02-05-pythagoras',
            'p:m2-01-09-composite-irregular-area',
            'j:m2-01-04-propositions-proof',
            'j:m3-02-03-frequency-estimate',
            'j:m1-03-01-coordinates-and-function',
            's:hs-31',
            'p:m1-01-05-decimal-position',
            'j:m1-00-01-positive-negative-numbers',
            'p:m1-08-01-letters-and-equation',
            'j:m1-02-02-linear-system',
            'j:m1-02-03-quadratic-equation',
            'p:m2-02-06-cylinder-and-cone-volume',
            's:hs-22',
            'j:m1-03-02-linear-function',
            'j:m1-03-04-inverse-proportion',
            'p:m1-05-02-divisibility-and-prime',
            's:hs-12',
            's:hs-11',
            's:hs-21',
            'j:m1-02-04-discriminant-vieta',
            's:hs-45',
            's:hs-25',
            'p:m4-02-01-pattern-arith-sequence-cycle',
            's:hs-28',
            's:hs-37',
            's:hs-38',
        })
        for node, story_id, grade in (
                ('p:m1-05-02-divisibility-and-prime', 'primes', 'p'),
                ('s:hs-12', 'logarithm', 's'),
                ('s:hs-11', 'logarithm', 's'),
                ('s:hs-21', 'complex', 's'),
                ('j:m1-02-04-discriminant-vieta', 'complex', 'j'),
                ('s:hs-45', 'normal', 's'),
                ('s:hs-25', 'normal', 's'),
                ('p:m4-02-01-pattern-arith-sequence-cycle', 'fibonacci', 'p'),
                ('s:hs-28', 'fibonacci', 's'),
                ('s:hs-37', 'ellipse', 's'),
                ('s:hs-38', 'ellipse', 's')):
            self.assertEqual(hooks[node]['story'], story_id, node)
            self.assertEqual(hooks[node]['grade'], grade, node)
        self.assertEqual(hooks['p:m1-01-05-decimal-position']['story'], 'zero')
        self.assertEqual(hooks['j:m1-00-01-positive-negative-numbers']['story'], 'zero')
        self.assertEqual(hooks['p:m1-08-01-letters-and-equation']['story'], 'algebra')
        self.assertEqual(hooks['j:m1-02-02-linear-system']['story'], 'algebra')
        self.assertEqual(hooks['j:m1-02-03-quadratic-equation']['story'], 'algebra')
        self.assertEqual(hooks['p:m2-02-06-cylinder-and-cone-volume']['story'], 'sphere')
        self.assertEqual(hooks['s:hs-22']['story'], 'sphere')
        self.assertEqual(hooks['j:m1-03-02-linear-function']['story'], 'coords')
        self.assertEqual(hooks['j:m1-03-04-inverse-proportion']['story'], 'coords')
        self.assertEqual(hooks['j:m2-05-02-similar-triangles']['story'], 'island')
        self.assertEqual(hooks['j:m2-05-02-similar-triangles']['grade'], 'j')
        self.assertEqual(hooks['j:m1-01-01-real-numbers']['story'], 'circle')
        self.assertEqual(hooks['j:m2-02-05-pythagoras']['story'], 'circle')
        self.assertEqual(hooks['p:m2-01-09-composite-irregular-area']['story'], 'circle')
        self.assertEqual(hooks['j:m2-01-04-propositions-proof']['story'], 'island')
        self.assertEqual(hooks['j:m3-02-03-frequency-estimate']['story'], 'prize')
        self.assertEqual(hooks['j:m1-03-01-coordinates-and-function']['story'], 'tangent')
        self.assertEqual(hooks['s:hs-31']['story'], 'tangent')
        self.assertEqual(hooks['s:hs-31']['grade'], 's')
        # 教学相遇点必须挂在有实验台的知识点上（lab=1），否则课堂页等不到实验容器
        k12_index = {it['k']: it for it in build.load_k12()['items']}
        for node in hooks:
            self.assertEqual(k12_index[node].get('lab'), 1, node)
        runtime = (ROOT / 'patch' / 'k12_runtime.js').read_text(encoding='utf-8')
        self.assertIn('var HISTORY_HOOKS = __HISTORY_HOOKS__;', runtime)
        self.assertNotIn("story: 'circle'", runtime)
        self.assertNotIn('__HISTORY_HOOKS__', (ROOT / 'dist' / 'primary.html').read_text(encoding='utf-8'))


class HistoryBrowser(test_p0.BrowserCase):
    def open_history(self, hash_part=''):
        self.page.goto('https://atlas.test/history.html' + hash_part)
        self.page.wait_for_selector('#grade-text p', timeout=5000)

    def test_circle_story_grades_and_experiment(self):
        self.open_history()
        self.assertEqual(self.page.locator('#grade-tabs [role="tab"]').count(), 3)
        p_text = self.page.locator('#grade-text').inner_text()
        self.page.locator('#grade-tabs [data-grade="j"]').click()
        j_text = self.page.locator('#grade-text').inner_text()
        self.assertNotEqual(p_text, j_text)
        self.assertIn('96', j_text)
        self.assertIn('tan', self.page.locator('#lab-explain').inner_text())
        self.page.locator('#grade-tabs [data-grade="s"]').click()
        self.assertIn('极限', self.page.locator('#grade-text').inner_text())
        self.assertIn('→', self.page.locator('#lab-explain').inner_text())

        # 两边同时割圆：96 边形有 96 个顶点，数值把 π 夹在中间。
        self.page.locator('#side-steps [data-n="96"]').click()
        vals = self.page.evaluate("""() => {
          const txt = id => parseFloat(document.getElementById(id).textContent);
          const count = id => document.getElementById(id).getAttribute('points').trim().split(' ').length;
          return {
            low: txt('arch-low'), high: txt('arch-high'), liu: txt('liu-low'),
            gap: txt('gap-band'), pi: Math.PI,
            ai: document.getElementById('arch-inner').getAttribute('data-sides'),
            ao: document.getElementById('arch-outer').getAttribute('data-sides'),
            li: document.getElementById('liu-inner').getAttribute('data-sides'),
            points: [count('arch-inner'), count('arch-outer'), count('liu-inner')]
          };
        }""")
        self.assertEqual((vals['ai'], vals['ao'], vals['li']), ('96', '96', '96'))
        self.assertEqual(vals['points'], [96, 96, 96])
        self.assertLess(vals['low'], vals['pi'])
        self.assertGreater(vals['high'], vals['pi'])
        self.assertAlmostEqual(vals['low'], vals['liu'], places=9)
        self.assertAlmostEqual(vals['gap'], vals['high'] - vals['low'], places=8)

        # 边数继续加倍到 3072，夹逼带变窄；没有布局/脚本错误。
        gap96 = vals['gap']
        self.page.locator('#side-steps [data-n="3072"]').click()
        gap3072 = float(self.page.locator('#gap-band').inner_text())
        self.assertLess(gap3072, gap96 / 10)
        self.assertEqual(self.page.locator('#liu-inner').get_attribute('data-sides'), '3072')

        # 先猜后证：答错给再试提示，答对解释原因。
        self.page.locator('#hist-quiz [data-answer="same"]').click()
        self.assertIn('再想一想', self.page.locator('#quiz-feedback').inner_text())
        self.page.locator('#hist-quiz [data-answer="grow"]').click()
        self.assertIn('猜对了', self.page.locator('#quiz-feedback').inner_text())

        self.assertIn('primary.html#open=m2-01-11-circle-circumference-and-area',
                      self.page.locator('#related-nodes').inner_html())

    def test_provenance_people_memory_and_deeplink(self):
        self.open_history()
        legend = self.page.locator('#source-legend').inner_text()
        for name in ('史料记载', '学术研究', '传说轶事', '情境改编'):
            self.assertIn(name, legend)
        self.page.locator('#source-liu-jiuzhang details summary').click()
        self.assertIn('割之弥细', self.page.locator('#source-liu-jiuzhang').inner_text())
        self.assertIn('情境改编', self.page.locator('#source-modern-sim').inner_text())

        # 完整刘徽小传默认打开；本地遇见记录重载后仍在。
        self.assertIn('九章算术', self.page.locator('#person-liu-hui').inner_text())
        self.assertEqual(self.page.locator('#met-count').inner_text(), '0')
        self.page.locator('[data-met="liu-hui"]').click()
        self.assertEqual(self.page.locator('#met-count').inner_text(), '1')
        self.page.reload()
        self.page.wait_for_selector('#hist-svg-arch polygon', timeout=5000)
        self.assertEqual(self.page.locator('#met-count').inner_text(), '1')
        self.assertIn('已遇见', self.page.locator('[data-met="liu-hui"]').inner_text())

        # 从搜索/外部深链进入某条出处时，直接展开并定位。
        self.page.evaluate("() => { location.hash = '#source=liu-jiuzhang'; }")
        self.page.wait_for_function("document.querySelector('#source-liu-jiuzhang details').open === true")
        self.assertIn('#source=liu-jiuzhang', self.page.url)

    def test_hub_search_and_lesson_hook(self):
        self.open('index')
        self.page.fill('#global-search', '割圆术')
        self.page.wait_for_function("srState.query === '割圆术'", timeout=3000)
        text = self.page.locator('#search-results').inner_text()
        self.assertIn('人类怎样算出一个圆', text)
        self.assertIn('刘徽', text)
        hrefs = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#story=circle', hrefs)
        self.assertIn('history.html#person=liu-hui', hrefs)

        self.page.fill('#global-search', '九章算术')
        self.page.wait_for_function("srState.query === '九章算术'", timeout=3000)
        hrefs2 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#source=liu-jiuzhang', hrefs2)

        self.page.fill('#global-search', '杨辉三角')
        self.page.wait_for_function("srState.query === '杨辉三角'", timeout=3000)
        hrefs3 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#story=triangle', hrefs3)
        self.assertIn('history.html#person=yang-hui', hrefs3)

        # B07–B10 新故事、人物与史料也进入中枢检索
        self.page.fill('#global-search', '婆罗摩笈多')
        self.page.wait_for_function("srState.query === '婆罗摩笈多'", timeout=3000)
        hrefs4 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#person=brahmagupta', hrefs4)
        self.assertIn('history.html#story=zero', hrefs4)

        # C11–C16 新故事、人物与史料也进入中枢检索
        self.page.fill('#global-search', '埃拉托色尼')
        self.page.wait_for_function("srState.query === '埃拉托色尼'", timeout=3000)
        hrefs5 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#person=eratosthenes', hrefs5)
        self.assertIn('history.html#story=primes', hrefs5)

        # D 系列嵌入补点的人物与术语也进入中枢检索
        self.page.fill('#global-search', '贝克莱')
        self.page.wait_for_function("srState.query === '贝克莱'", timeout=3000)
        hrefs6 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#person=george-berkeley', hrefs6)
        self.assertIn('history.html#story=tangent', hrefs6)

        self.page.fill('#global-search', '天元术')
        self.page.wait_for_function("srState.query === '天元术'", timeout=3000)
        hrefs7 = self.page.locator('#search-results [data-history-link]').evaluate_all(
            'els => els.map(e => e.getAttribute("href"))')
        self.assertIn('history.html#person=li-ye', hrefs7)
        self.assertIn('history.html#story=algebra', hrefs7)

        # 首页有第三维入口；小学圆面积正文自然出现历史相遇点。
        self.assertIn('history.html', self.page.locator('#hist-banner').get_attribute('href'))
        self.open('primary', 'm2-01-11-circle-circumference-and-area')
        hint = self.page.locator('.k12-history-hint')
        hint.wait_for(state='visible', timeout=5000)
        self.assertIn('人类怎样算出一个圆', hint.inner_text())
        self.assertEqual(hint.locator('a').get_attribute('href'), 'history.html#story=circle&grade=p')

    def test_island_measurement_and_story_switch(self):
        self.open_history()
        self.assertGreaterEqual(self.page.locator('#story-nav [data-story]').count(), 3)
        self.page.locator('#story-nav [data-story="island"]').click()
        self.page.wait_for_selector('#island-svg', timeout=5000)
        self.assertIn('站在海边', self.page.locator('#hero-title').inner_text())
        self.assertIn('#story=island', self.page.url)

        # 默认 h=2, d=8, a=4, b=6 → D=16, H=10。
        self.assertEqual(self.page.locator('#island-D').inner_text(), '16.00 米')
        self.assertEqual(self.page.locator('#island-H').inner_text(), '10.00 米')
        self.assertEqual(self.page.locator('#island-diff').inner_text(), '2 米')

        # 改 d=12、a=4、b=8 → D=12, H=8。
        def set_range(id_, value):
            self.page.evaluate("(args) => { const x=document.getElementById(args[0]); x.value=args[1]; x.dispatchEvent(new Event('input',{bubbles:true})); }", [id_, str(value)])
        set_range('island-d', 12)
        set_range('island-b', 8)
        self.assertEqual(self.page.locator('#island-D').inner_text(), '12.00 米')
        self.assertEqual(self.page.locator('#island-H').inner_text(), '8.00 米')
        self.assertIn('4 米', self.page.locator('#island-diff').inner_text())

        # b=a 时视线在表前不相交。
        set_range('island-b', 4)
        self.assertEqual(self.page.locator('#island-D').inner_text(), '—')
        self.assertIn('不相交', self.page.locator('#island-result-main').inner_text())
        self.assertIn('b > a', self.page.locator('#island-formula').inner_text())

        # 三学段文本确有区别；初中版挂到相似三角形原课。
        p_text = self.page.locator('#grade-text').inner_text()
        self.page.locator('#grade-tabs [data-grade="j"]').click()
        j_text = self.page.locator('#grade-text').inner_text()
        self.assertIn('相似', j_text)
        self.assertNotEqual(p_text, j_text)
        self.page.locator('#grade-tabs [data-grade="s"]').click()
        self.assertIn('重差', self.page.locator('#grade-text').inner_text())
        related = self.page.locator('#related-nodes').inner_html()
        self.assertIn('junior.html#open=m2-05-02-similar-triangles', related)
        self.assertIn('海岛算经', self.page.locator('#source-haidao-original').inner_text())

        # 书架切换写入历史记录，浏览器后退回到初始手稿。
        self.page.go_back()
        self.page.wait_for_selector('#hist-svg-arch', timeout=5000)
        self.assertIn('人类怎样算出一个圆', self.page.locator('#hero-title').inner_text())

    def test_triangle_lab_modes_and_reveal(self):
        self.open_history('#story=triangle')
        self.page.wait_for_selector('#triangle-grid .hist-tri-cell', timeout=5000)
        self.assertIn('数字三角形', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('[data-tri-input]').count(), 2)

        # 先填错：提示再想一想，并且不出现第 7 行。
        inputs = self.page.locator('[data-tri-input]')
        inputs.nth(0).fill('9')
        inputs.nth(1).fill('10')
        self.page.locator('#tri-check').click()
        self.assertIn('再想一想', self.page.locator('#triangle-feedback').inner_text())
        self.assertEqual(self.page.locator('#tri-row-6').count(), 0)

        # 填对两个空，长出 1 6 15 20 15 6 1。
        inputs.nth(0).fill('10')
        inputs.nth(1).fill('10')
        self.page.locator('#tri-check').click()
        self.assertIn('填对了', self.page.locator('#triangle-feedback').inner_text())
        row6 = self.page.locator('#tri-row-6 .hist-tri-cell span').all_text_contents()
        self.assertEqual(row6, ['1', '6', '15', '20', '15', '6', '1'])

        # 看行和、看组合：模式切换更新说明，网格呈现对应状态。
        self.page.locator('[data-tmode="sum"]').click()
        self.assertTrue(self.page.locator('#triangle-grid').evaluate('el => el.classList.contains("is-sum")'))
        self.assertIn('2ⁿ', self.page.locator('#triangle-explain').inner_text())
        self.page.locator('#grade-tabs [data-grade="j"]').click()
        self.page.locator('[data-tmode="combo"]').click()
        self.assertTrue(self.page.locator('#triangle-grid').evaluate('el => el.classList.contains("is-combo")'))
        self.assertIn('C(n,k)', self.page.locator('#triangle-explain').inner_text())
        self.assertIn('C(6,3)', self.page.locator('#tri-row-6 .hist-tri-cell').nth(3).get_attribute('data-combo'))

        # 点一个数，能看见肩上的两个数；重置后恢复两个输入。
        self.page.locator('#tri-row-5 [data-k="2"]').click()
        self.assertEqual(self.page.locator('#triangle-grid .is-parent').count(), 2)
        self.assertEqual(self.page.locator('#triangle-grid .is-active').count(), 1)
        self.assertIn('4 + 6', self.page.locator('#triangle-hint').inner_text())
        self.page.locator('#tri-reset').click()
        self.assertEqual(self.page.locator('[data-tri-input]').count(), 2)
        self.assertEqual(self.page.locator('#tri-row-6').count(), 0)

        # 切换观察角度不丢掉已填但尚未提交的空。
        self.page.locator('#tri-reset').click()
        self.page.locator('[data-tri-input]').nth(0).fill('10')
        self.page.locator('[data-tmode="sum"]').click()
        self.page.locator('[data-tmode="add"]').click()
        self.assertEqual(self.page.locator('[data-tri-input]').nth(0).input_value(), '10')

        # 人物与史料随故事切换：当前故事三位人物在前，可在出处中打开杨辉资料。
        self.assertIn('杨辉', self.page.locator('#hist-people').inner_text())
        self.assertIn('本故事出场', self.page.locator('#hist-people').inner_text())
        self.page.locator('#source-mac-yang-hui details summary').click()
        self.assertIn('1261', self.page.locator('#source-mac-yang-hui').inner_text())

    def test_prize_fair_share_and_hook(self):
        self.open_history('#story=prize')
        self.page.wait_for_selector('#prize-paths .prize-path', timeout=5000)
        self.assertIn('比赛中断了', self.page.locator('#hero-title').inner_text())
        self.assertGreaterEqual(self.page.locator('#story-nav [data-story]').count(), 5)
        # 1654 原例：先赢 3 局、2:1 → 48:16，4 种等可能结局中 3 种归甲
        self.assertEqual(self.page.locator('#prize-A').inner_text(), '48 枚')
        self.assertEqual(self.page.locator('#prize-B').inner_text(), '16 枚')
        self.assertEqual(self.page.locator('#prize-ratio').inner_text(), '3/4')
        self.assertEqual(self.page.locator('#prize-paths .prize-path').count(), 4)
        self.assertEqual(self.page.locator('#prize-paths .prize-path.is-a').count(), 3)
        self.assertIn('64 × 3/4', self.page.locator('#prize-formula').inner_text())
        self.assertIn('《猜度术》', self.page.locator('#timeline').inner_text())

        # 2:0 → 7/8；1:1 → 1/2
        self.page.locator('#prize-presets [data-score="3,2,0"]').click()
        self.assertEqual(self.page.locator('#prize-A').inner_text(), '56 枚')
        self.assertEqual(self.page.locator('#prize-B').inner_text(), '8 枚')
        self.page.locator('#prize-presets [data-score="3,1,1"]').click()
        self.assertEqual(self.page.locator('#prize-A').inner_text(), '32 枚')
        self.assertEqual(self.page.locator('#prize-B').inner_text(), '32 枚')

        # 多局模拟：频率围绕理论比例波动，改比分后清空旧结果
        self.page.locator('#prize-presets [data-score="3,2,1"]').click()
        self.page.locator('#prize-sim').click()
        sim = self.page.locator('#prize-sim-out').inner_text()
        self.assertIn('模拟 200 场', sim)
        self.assertIn('理论比例 75.0%', sim)
        self.page.locator('#prize-presets [data-score="3,1,1"]').click()
        self.assertIn('点「模拟 200 场」', self.page.locator('#prize-sim-out').inner_text())

        # 高中概率节点与初中求解方法节点都接回故事
        self.assertIn('junior.html#open=m3-02-02-probability-methods',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('费马', self.page.locator('#hist-people').inner_text())
        self.open('junior', 'm3-02-02-probability-methods')
        hint = self.page.locator('.k12-history-hint')
        hint.wait_for(state='visible', timeout=5000)
        self.assertIn('比赛中断了', hint.inner_text())
        self.assertEqual(hint.locator('a').get_attribute('href'), 'history.html#story=prize&grade=j')

    def test_tangent_secant_to_tangent_and_hook(self):
        self.open_history('#story=tangent')
        self.page.wait_for_selector('#tan-scene .tan-sec', timeout=5000)
        self.assertIn('一条切线', self.page.locator('#hero-title').inner_text())
        self.assertGreaterEqual(self.page.locator('#story-nav [data-story]').count(), 5)
        # x=0.8, h=1 → 割线 2.6，切线 1.6，差 1
        self.assertEqual(self.page.locator('#tan-sec').inner_text(), '2.60')
        self.assertEqual(self.page.locator('#tan-tan').inner_text(), '1.60')
        self.assertEqual(self.page.locator('#tan-gap').inner_text(), '1.00')
        self.assertIn('费马「拟等法」', self.page.locator('#tan-fermat').inner_text())
        self.page.locator('#tan-steps [data-h="0.01"]').click()
        self.assertEqual(self.page.locator('#tan-sec').inner_text(), '1.61')
        self.assertEqual(self.page.locator('#tan-gap').inner_text(), '0.01')
        self.assertIn('0.001', self.page.locator('#tan-result-note').inner_text())
        # h 缩小时切线斜率不变，且 SVG 描述已同步读数
        self.assertIn('0.01', self.page.locator('#tan-svg-desc').text_content())
        self.assertIn('senior.html#open=hs-30', self.page.locator('#related-nodes').inner_html())
        self.assertIn('贝克莱', self.page.locator('#hist-people').inner_text())
        self.assertIn('1734', self.page.locator('#timeline').inner_text())

        self.open('senior', 'hs-30')
        hint = self.page.locator('.k12-history-hint')
        hint.wait_for(state='visible', timeout=5000)
        self.assertIn('一条切线', hint.inner_text())
        self.assertEqual(hint.locator('a').get_attribute('href'), 'history.html#story=tangent&grade=s')

        # 切线水平：x=0 时斜率为 0，正是 y=x² 的最低点，也是极值问题的入口
        self.open_history('#story=tangent')
        self.page.wait_for_selector('#tan-scene .tan-sec', timeout=5000)
        self.page.locator('#tan-steps [data-x="0"]').click()
        self.assertEqual(self.page.locator('#tan-x-val').inner_text(), '0.0')
        self.assertEqual(self.page.locator('#tan-tan').inner_text(), '0.00')
        self.assertEqual(self.page.locator('#tan-sec').inner_text(), '1.00')
        self.assertIn('水平', self.page.locator('#tan-result-note').inner_text())
        self.open('senior', 'hs-31')
        hint2 = self.page.locator('.k12-history-hint')
        hint2.wait_for(state='visible', timeout=5000)
        self.assertIn('切线水平', hint2.inner_text())
        self.assertEqual(hint2.locator('a').get_attribute('href'), 'history.html#story=tangent&grade=s')

    def test_nightingale_charts_and_provenance(self):
        self.open_history('#story=nightingale')
        self.page.wait_for_selector('#ng-scene .ng-sector', timeout=5000)
        self.assertIn('一张统计图', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('#story-nav [data-story]').count(), 16)
        # 1855-01 峰值：3168 人，传染病年化率 1022.8‰
        self.assertEqual(self.page.locator('#ng-army').inner_text(), '32,393 人')
        self.assertEqual(self.page.locator('#ng-total').inner_text(), '3,168 人')
        self.assertEqual(self.page.locator('#ng-drate').inner_text(), '1022.8‰')
        self.assertIn('12×1000×2761÷32393', self.page.locator('#ng-formula').inner_text())
        self.assertEqual(self.page.locator('#ng-scene .ng-sector.is-on').count(), 1)
        self.assertEqual(self.page.locator('#ng-scene .ng-sector').count(), 24)

        # 换月与换图形：数字跟着变，三种画法都可读
        self.page.locator('#ng-presets [data-ngm="23"]').click()
        self.assertEqual(self.page.locator('#ng-month-val').inner_text(), '1856-03')
        self.assertEqual(self.page.locator('#ng-drate').inner_text(), '3.9‰')
        self.page.locator('[data-ngmode="bar"]').click()
        self.assertEqual(self.page.locator('#ng-scene rect.ng-dis').count(), 24)
        self.page.locator('[data-ngmode="line"]').click()
        self.assertEqual(self.page.locator('#ng-scene path.ng-line').count(), 3)
        self.assertIn('1856-03', self.page.locator('#ng-svg-desc').text_content())

        # 史实纠偏与出处可查
        self.page.locator('#source-mcdonald-2014 details summary').click()
        self.assertIn('卫生与补给委员会', self.page.locator('#source-mcdonald-2014').inner_text())
        self.assertIn('primary.html#open=m3-02-01-bar-and-line-chart',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('普莱费尔', self.page.locator('#hist-people').inner_text())
        self.assertIn('1786', self.page.locator('#timeline').inner_text())
        self.open('primary', 'm3-02-01-bar-and-line-chart')
        hint = self.page.locator('.k12-history-hint')
        hint.wait_for(state='visible', timeout=5000)
        self.assertIn('一张统计图', hint.inner_text())
        self.assertEqual(hint.locator('a').get_attribute('href'), 'history.html#story=nightingale&grade=p')

    def test_zero_placeholder_lab(self):
        self.open_history('#story=zero')
        self.page.wait_for_selector('#zero-board .zero-col', timeout=5000)
        self.assertIn('空位', self.page.locator('#hero-title').inner_text())
        # 默认 205：三个数位，中间的 0 是占位
        self.assertEqual(self.page.locator('#zero-board .zero-col').count(), 3)
        self.assertEqual(self.page.locator('#zero-board .zero-digit').all_text_contents(), ['2', '0', '5'])
        self.assertEqual(self.page.locator('#zero-board .zero-col.is-zero').count(), 1)
        self.assertEqual(self.page.locator('#zero-value').inner_text(), '205')
        self.assertEqual(self.page.locator('#zero-diff').inner_text(), '不变')
        # 抽掉 0：空位留在百位，2 和 5 一起右移降位
        self.page.locator('#zero-drop').click()
        self.assertEqual(self.page.locator('#zero-value').inner_text(), '25')
        self.assertEqual(self.page.locator('#zero-diff').inner_text(), '少了 180')
        self.assertEqual(self.page.locator('#zero-board .zero-col.is-empty').count(), 1)
        self.assertEqual(self.page.locator('#zero-board .zero-digit').all_text_contents(), ['·', '2', '5'])
        self.assertIn('205 → 25', self.page.locator('#zero-result-main').inner_text())
        self.assertEqual(self.page.locator('#zero-drop').inner_text(), '把 0 放回空位')
        # 放回后还原
        self.page.locator('#zero-drop').click()
        self.assertEqual(self.page.locator('#zero-value').inner_text(), '205')
        # 五位数 10203：两个 0 都占位，抽掉后变成 123
        self.page.locator('#zero-presets [data-zpreset="10203"]').click()
        self.assertEqual(self.page.locator('#zero-board .zero-col').count(), 5)
        self.assertEqual(self.page.locator('#zero-board .zero-col.is-zero').count(), 2)
        self.assertEqual(self.page.locator('#zero-value').inner_text(), '10203')
        self.page.locator('#zero-drop').click()
        self.assertEqual(self.page.locator('#zero-value').inner_text(), '123')
        self.assertEqual(self.page.locator('#zero-diff').inner_text(), '少了 10080')
        self.assertIn('primary.html#open=m1-01-05-decimal-position',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('婆罗摩笈多', self.page.locator('#hist-people').inner_text())
        self.assertIn('婆什迦罗第二', self.page.locator('#timeline').inner_text())
        self.page.locator('#grade-tabs [data-grade="s"]').click()
        self.assertIn('0÷0', self.page.locator('#grade-text').inner_text())

    def test_algebra_elimination_lab(self):
        self.open_history('#story=algebra')
        self.page.wait_for_selector('#alg-body tr', timeout=5000)
        self.assertIn('未知数', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('#alg-body tr').count(), 3)
        self.assertEqual(self.page.locator('#alg-step').inner_text(), '第 1 / 4 步')
        self.assertEqual(self.page.locator('#alg-tag').inner_text(), '原题')
        self.assertEqual(self.page.locator('#alg-high').inner_text(), '—')
        # 逐步消元：第 1 步消第一列，第 2 步消第二列，第 3 步回代
        self.page.locator('#alg-next').click()
        self.assertEqual(self.page.locator('#alg-step').inner_text(), '第 2 / 4 步')
        self.assertEqual(self.page.locator('#alg-body .alg-cell.is-zero').count(), 2)
        self.assertIn('24', self.page.locator('#alg-body tr').nth(1).inner_text())
        self.page.locator('#alg-next').click()
        self.assertEqual(self.page.locator('#alg-step').inner_text(), '第 3 / 4 步')
        self.assertEqual(self.page.locator('#alg-body .alg-cell.is-zero').count(), 3)
        self.assertIn('99', self.page.locator('#alg-body tr').nth(2).inner_text())
        self.assertEqual(self.page.locator('#alg-low').inner_text(), '—')
        self.page.locator('#alg-next').click()
        self.assertEqual(self.page.locator('#alg-step').inner_text(), '第 4 / 4 步')
        self.assertEqual(self.page.locator('#alg-tag').inner_text(), '完成')
        self.assertTrue(self.page.locator('#alg-next').is_disabled())
        self.assertEqual(self.page.locator('#alg-high').inner_text(), '9.25 斗')
        self.assertEqual(self.page.locator('#alg-mid').inner_text(), '4.25 斗')
        self.assertEqual(self.page.locator('#alg-low').inner_text(), '2.75 斗')
        self.assertEqual(self.page.locator('#alg-body .alg-cell.is-solved').count(), 3)
        # 重新开始回到原题
        self.page.locator('#alg-reset').click()
        self.assertEqual(self.page.locator('#alg-step').inner_text(), '第 1 / 4 步')
        self.assertEqual(self.page.locator('#alg-high').inner_text(), '—')
        self.assertFalse(self.page.locator('#alg-next').is_disabled())
        self.assertIn('junior.html#open=m1-02-02-linear-system',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('李冶', self.page.locator('#hist-people').inner_text())
        self.assertIn('朱世杰', self.page.locator('#hist-people').inner_text())
        self.assertIn('天元术', self.page.locator('#timeline').inner_text())

    def test_sphere_slices_lab(self):
        self.open_history('#story=sphere')
        self.page.wait_for_selector('#sphere-scene rect.sphere-slice', timeout=5000)
        self.assertIn('球', self.page.locator('#hero-title').inner_text())
        # 默认 n=8：中点法 4.22190，真值 4.18879
        self.assertEqual(self.page.locator('#sphere-n').inner_text(), '8')
        self.assertEqual(self.page.locator('#sphere-scene rect.sphere-slice').count(), 8)
        self.assertEqual(self.page.locator('#sphere-approx').inner_text(), '4.22152')
        self.assertEqual(self.page.locator('#sphere-true').inner_text(), '4.18879')
        self.assertIn('+0.78%', self.page.locator('#sphere-error').inner_text())
        # n=64：薄片数增加，误差收窄，虚线轮廓仍在最上层
        self.page.locator('#sphere-steps [data-sn="64"]').click()
        self.assertEqual(self.page.locator('#sphere-scene rect.sphere-slice').count(), 64)
        self.assertEqual(self.page.locator('#sphere-n').inner_text(), '64')
        approx64 = float(self.page.locator('#sphere-approx').inner_text())
        self.assertLess(abs(approx64 - 4.18879), 0.001)
        self.assertIn('64', self.page.locator('#sphere-svg-desc').text_content())
        self.assertIn('已经非常接近真值', self.page.locator('#sphere-error').inner_text())
        self.assertTrue(self.page.locator('#sphere-scene').evaluate(
            'g => { const rects = g.querySelectorAll("rect.sphere-slice");'
            ' const ghost = g.querySelector(".sphere-ghost");'
            ' return !!(ghost.compareDocumentPosition(rects[rects.length - 1]) & Node.DOCUMENT_POSITION_PRECEDING); }'))
        # 层数少时：4 层，误差变大
        self.page.locator('#sphere-steps [data-sn="4"]').click()
        self.assertEqual(self.page.locator('#sphere-scene rect.sphere-slice').count(), 4)
        self.assertEqual(self.page.locator('#sphere-approx').inner_text(), '4.31969')
        # 滑块联动
        self.page.evaluate("""() => { const r=document.getElementById('sphere-range'); r.value='2'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#sphere-n').inner_text(), '16')
        self.assertEqual(self.page.locator('#sphere-scene rect.sphere-slice').count(), 16)
        self.assertIn('senior.html#open=hs-22', self.page.locator('#related-nodes').inner_html())
        self.assertIn('祖暅', self.page.locator('#hist-people').inner_text())
        self.assertIn('开普勒', self.page.locator('#hist-people').inner_text())
        self.assertIn('1615', self.page.locator('#timeline').inner_text())

    def test_coords_lab_modes(self):
        self.open_history('#story=coords')
        self.page.wait_for_selector('#coord-scene .coord-point', timeout=5000)
        self.assertIn('两个数', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(2, 3)')
        self.assertEqual(self.page.locator('#coord-quad').inner_text(), '第一象限')
        self.assertEqual(self.page.locator('#coord-x-out').inner_text(), '2')
        self.assertEqual(self.page.locator('#coord-y-out').inner_text(), '3')
        # 拖 x 到 -4、y 到 0 → 负半轴；再拖 y 到 3 → 第二象限
        self.page.evaluate("""() => { const r=document.getElementById('coord-x'); r.value='0'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(-4, 3)')
        self.assertEqual(self.page.locator('#coord-quad').inner_text(), '第二象限')
        self.page.evaluate("""() => { const r=document.getElementById('coord-y'); r.value='0'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#coord-quad').inner_text(), 'x 轴负半轴')
        self.page.evaluate("""() => { const r=document.getElementById('coord-y'); r.value='-2'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#coord-quad').inner_text(), '第三象限')
        # 切到一次函数：x 从 -4 越界，自动落到合法起点 1 → y=3；纵坐标滑块隐藏
        self.page.locator('#coord-modes [data-cmode="linear"]').click()
        self.assertTrue(self.page.locator('#coord-y').evaluate('x => x.hidden'))
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(1, 3)')
        self.assertEqual(self.page.locator('#coord-scene .coord-line').count(), 1)
        self.assertIn('y = 2x + 1', self.page.locator('#coord-chart-title').inner_text())
        # 在直线上拖 x：滑块第 10 格对应 x=2 → y=5
        self.page.evaluate("""() => { const r=document.getElementById('coord-x'); r.value='9'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(2, 5)')
        # 切到反比例：两支曲线，x=2 → y=2
        self.page.locator('#coord-modes [data-cmode="inverse"]').click()
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(2, 2)')
        self.assertEqual(self.page.locator('#coord-scene .coord-curve').count(), 2)
        self.assertIn('y = 4/x', self.page.locator('#coord-chart-title').inner_text())
        # 切回定位：纵坐标滑块重新出现，y 保留 -2
        self.page.locator('#coord-modes [data-cmode="point"]').click()
        self.assertFalse(self.page.locator('#coord-y').evaluate('x => x.hidden'))
        self.assertEqual(self.page.locator('#coord-x-out').inner_text(), '2')
        self.assertEqual(self.page.locator('#coord-pair').inner_text(), '(2, -2)')
        self.assertIn('junior.html#open=m1-03-02-linear-function',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('笛卡尔', self.page.locator('#hist-people').inner_text())

    def test_primes_sieve_lab(self):
        self.open_history('#story=primes')
        self.page.wait_for_selector('#pr-grid .pr-cell', timeout=5000)
        self.assertIn('质数', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('#pr-grid .pr-cell').count(), 100)
        self.assertEqual(self.page.locator('#pr-left').inner_text(), '99')
        self.assertEqual(self.page.locator('#pr-removed').inner_text(), '0')
        self.assertEqual(self.page.locator('#pr-pivots').inner_text(), '—')
        self.assertEqual(self.page.locator('#pr-tag').inner_text(), '第 1 / 5 步')
        self.assertEqual(self.page.locator('#pr-grid .pr-cell.is-gone').count(), 1)
        # 依次划去 2、3、5、7 的倍数：50 → 34 → 28 → 25
        for left, removed in (('50', '49'), ('34', '65'), ('28', '71'), ('25', '74')):
            self.page.locator('#pr-next').click()
            self.assertEqual(self.page.locator('#pr-left').inner_text(), left)
            self.assertEqual(self.page.locator('#pr-removed').inner_text(), removed)
        self.assertEqual(self.page.locator('#pr-pivots').inner_text(), '2、3、5、7')
        self.assertEqual(self.page.locator('#pr-grid .pr-cell.is-gone').count(), 75)
        self.assertEqual(self.page.locator('#pr-grid .pr-cell.is-prime').count(), 25)
        self.assertEqual(self.page.locator('#pr-grid .pr-cell.is-pivot').inner_text(), '7')
        self.assertTrue(self.page.locator('#pr-next').is_disabled())
        self.assertEqual(self.page.locator('#pr-next').inner_text(), '已经筛完')
        self.assertIn('25 个质数', self.page.locator('#pr-result-note').inner_text())
        self.page.locator('#pr-reset').click()
        self.assertEqual(self.page.locator('#pr-left').inner_text(), '99')
        self.assertFalse(self.page.locator('#pr-next').is_disabled())
        self.assertIn('primary.html#open=m1-05-02-divisibility-and-prime',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('欧几里得', self.page.locator('#hist-people').inner_text())

    def test_logarithm_ruler_lab(self):
        self.open_history('#story=logarithm')
        self.page.wait_for_selector('#log-scene .log-seg', timeout=5000)
        self.assertIn('对数', self.page.locator('#hero-title').inner_text())
        self.assertEqual(self.page.locator('#log-scene .log-seg').count(), 2)
        self.assertEqual(self.page.locator('#log-scene .log-end').count(), 1)
        self.assertEqual(self.page.locator('#log-la').inner_text(), '0.4771')
        self.assertEqual(self.page.locator('#log-lb').inner_text(), '0.8451')
        self.assertEqual(self.page.locator('#log-sum').inner_text(), '1.3222')
        self.assertEqual(self.page.locator('#log-prod').inner_text(), '21')
        self.assertEqual(self.page.locator('#log-result-main').inner_text(), '3 × 7 = 21')
        self.assertEqual(self.page.locator('#log-la-label').inner_text(), 'log₁₀ 3')
        self.assertIn('log₁₀3 + log₁₀7 = 0.4771 + 0.8451 = 1.3222', self.page.locator('#log-formula').inner_text())
        # 换一对数：12 × 25
        self.page.locator('#log-presets [data-logpair="1"]').click()
        self.assertEqual(self.page.locator('#log-chart-title').inner_text(), '12 × 25')
        self.assertEqual(self.page.locator('#log-la').inner_text(), '1.0792')
        self.assertEqual(self.page.locator('#log-lb').inner_text(), '1.3979')
        self.assertEqual(self.page.locator('#log-sum').inner_text(), '2.4771')
        self.assertEqual(self.page.locator('#log-prod').inner_text(), '300')
        # 小数也能用：1.5 × 6
        self.page.locator('#log-presets [data-logpair="2"]').click()
        self.assertEqual(self.page.locator('#log-la').inner_text(), '0.1761')
        self.assertEqual(self.page.locator('#log-lb').inner_text(), '0.7782')
        self.assertEqual(self.page.locator('#log-sum').inner_text(), '0.9542')
        self.assertEqual(self.page.locator('#log-prod').inner_text(), '9')
        self.assertEqual(self.page.locator('#log-result-main').inner_text(), '1.5 × 6 = 9')
        self.assertIn('senior.html#open=hs-12', self.page.locator('#related-nodes').inner_html())
        self.assertIn('纳皮尔', self.page.locator('#hist-people').inner_text())

    def test_complex_plane_lab(self):
        self.open_history('#story=complex')
        self.page.wait_for_selector('#cx-scene .cx-point', timeout=5000)
        self.assertIn('平方', self.page.locator('#hero-title').inner_text())
        # 默认 3 次方：(2+i)³ = 2+11i，共轭 2−11i，相加为 4
        self.assertEqual(self.page.locator('#cx-n').inner_text(), '3')
        self.assertEqual(self.page.locator('#cx-z').inner_text(), '2 + 11i')
        self.assertEqual(self.page.locator('#cx-zc').inner_text(), '2 − 11i')
        self.assertEqual(self.page.locator('#cx-sum').inner_text(), '4')
        self.assertEqual(self.page.locator('#cx-result-main').inner_text(),
                         '(2+i) 的 3 次方 + (2−i) 的 3 次方 = 4')
        self.assertEqual(self.page.locator('#cx-scene .cx-point.is-on').count(), 2)
        self.assertEqual(self.page.locator('#cx-scene .cx-ray.is-on').count(), 2)
        # 1 次方：2 ± i，和 4
        self.page.locator('#cx-steps [data-cxn="1"]').click()
        self.assertEqual(self.page.locator('#cx-z').inner_text(), '2 + i')
        self.assertEqual(self.page.locator('#cx-zc').inner_text(), '2 − i')
        self.assertEqual(self.page.locator('#cx-sum').inner_text(), '4')
        self.assertEqual(self.page.locator('#cx-result-main').inner_text(), '(2+i) + (2−i) 的 1 次方 = 4')
        # 2 次方：3 ± 4i，和 6
        self.page.locator('#cx-steps [data-cxn="2"]').click()
        self.assertEqual(self.page.locator('#cx-z').inner_text(), '3 + 4i')
        self.assertEqual(self.page.locator('#cx-zc').inner_text(), '3 − 4i')
        self.assertEqual(self.page.locator('#cx-sum').inner_text(), '6')
        self.assertIn('senior.html#open=hs-21', self.page.locator('#related-nodes').inner_html())
        self.assertIn('卡尔达诺', self.page.locator('#hist-people').inner_text())

    def test_normal_coin_bell_lab(self):
        self.open_history('#story=normal')
        self.page.wait_for_selector('#norm-scene .norm-bar', timeout=5000)
        self.assertIn('硬币', self.page.locator('#hero-title').inner_text())
        # 默认 n=8：C(8,4)/2⁸ = 0.2734，正态峰值 1/(σ√2π) = 0.2821
        self.assertEqual(self.page.locator('#norm-n').inner_text(), '8')
        self.assertEqual(self.page.locator('#norm-scene .norm-bar').count(), 9)
        self.assertEqual(self.page.locator('#norm-scene .norm-curve').count(), 1)
        self.assertEqual(self.page.locator('#norm-center').inner_text(), '0.2734')
        self.assertEqual(self.page.locator('#norm-peak').inner_text(), '0.2821')
        self.assertEqual(self.page.locator('#norm-ms').inner_text(), '4.0000 / 1.4142')
        self.assertIn('P(X = 4) = C(8,4)/2^8 = 0.2734', self.page.locator('#norm-formula').inner_text())
        # n=4：5 根柱子，中心 0.3750，峰值 0.3989
        self.page.locator('#norm-steps [data-nn="4"]').click()
        self.assertEqual(self.page.locator('#norm-scene .norm-bar').count(), 5)
        self.assertEqual(self.page.locator('#norm-center').inner_text(), '0.3750')
        self.assertEqual(self.page.locator('#norm-peak').inner_text(), '0.3989')
        self.assertEqual(self.page.locator('#norm-ms').inner_text(), '2.0000 / 1.0000')
        # n=32：33 根柱子，中心概率与曲线峰值几乎贴住
        self.page.locator('#norm-steps [data-nn="32"]').click()
        self.assertEqual(self.page.locator('#norm-scene .norm-bar').count(), 33)
        self.assertEqual(self.page.locator('#norm-center').inner_text(), '0.1399')
        self.assertEqual(self.page.locator('#norm-peak').inner_text(), '0.1410')
        self.assertEqual(self.page.locator('#norm-ms').inner_text(), '16.0000 / 2.8284')
        self.assertIn('senior.html#open=hs-45', self.page.locator('#related-nodes').inner_html())
        self.assertIn('棣莫弗', self.page.locator('#hist-people').inner_text())

    def test_fibonacci_rabbits_lab(self):
        self.open_history('#story=fibonacci')
        self.page.wait_for_selector('#fib-scene .fib-bar', timeout=5000)
        self.assertIn('兔子', self.page.locator('#hero-title').inner_text())
        # 默认第 8 个月：21 对，比值 21/13 ≈ 1.6154
        self.assertEqual(self.page.locator('#fib-n').inner_text(), '8')
        self.assertEqual(self.page.locator('#fib-fn').inner_text(), '21')
        self.assertEqual(self.page.locator('#fib-pairs').inner_text(), '21 对')
        self.assertEqual(self.page.locator('#fib-ratio').inner_text(), '1.6154')
        self.assertEqual(self.page.locator('#fib-formula').inner_text(), 'F8 = F7 + F6：13 + 8 = 21')
        self.assertEqual(self.page.locator('#fib-scene .fib-bar').count(), 8)
        self.assertEqual(self.page.locator('#fib-scene .fib-bar.is-on').count(), 1)
        # 拖到第 12 个月：144 对，比值 1.6180
        self.page.evaluate("""() => { const r=document.getElementById('fib-range'); r.value='12'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#fib-fn').inner_text(), '144')
        self.assertEqual(self.page.locator('#fib-ratio').inner_text(), '1.6180')
        self.assertEqual(self.page.locator('#fib-scene .fib-bar').count(), 12)
        # 第 1 个月只有 1 对，比值还算不出来
        self.page.evaluate("""() => { const r=document.getElementById('fib-range'); r.value='1'; r.dispatchEvent(new Event('input',{bubbles:true})); }""")
        self.assertEqual(self.page.locator('#fib-fn').inner_text(), '1')
        self.assertEqual(self.page.locator('#fib-ratio').inner_text(), '—')
        self.assertEqual(self.page.locator('#fib-scene .fib-bar').count(), 1)
        self.assertIn('primary.html#open=m4-02-01-pattern-arith-sequence-cycle',
                      self.page.locator('#related-nodes').inner_html())
        self.assertIn('斐波那契', self.page.locator('#hist-people').inner_text())

    def test_ellipse_and_hyperbola_lab(self):
        self.open_history('#story=ellipse')
        self.page.wait_for_selector('#ell-scene .ell-curve', timeout=5000)
        self.assertIn('行星', self.page.locator('#hero-title').inner_text())
        # 默认椭圆 e=0.60：b=0.800，PF₁=1.300，PF₂=0.700，和恒为 2.000
        self.assertEqual(self.page.locator('#ell-tag').inner_text(), '椭圆')
        self.assertEqual(self.page.locator('#ell-comb-label').inner_text(), 'PF₁ + PF₂')
        self.assertEqual(self.page.locator('#ell-pf1').inner_text(), '1.300')
        self.assertEqual(self.page.locator('#ell-pf2').inner_text(), '0.700')
        self.assertEqual(self.page.locator('#ell-comb').inner_text(), '2.000')
        self.assertEqual(self.page.locator('#ell-cb').inner_text(), '0.60 / 0.800')
        self.assertEqual(self.page.locator('#ell-ecc').inner_text(), '0.60')
        self.assertEqual(self.page.locator('#ell-formula').inner_text(), 'a² = b² + c²：1² = 0.800² + 0.60²')
        self.assertEqual(self.page.locator('#ell-scene .ell-curve').count(), 1)
        self.assertEqual(self.page.locator('#ell-scene .ell-focus').count(), 2)
        # 切到双曲线：e 重置为 1.30，两支曲线，PF₁ − PF₂ = 2.000
        self.page.locator('#ell-modes [data-emode="hyperbola"]').click()
        self.assertEqual(self.page.locator('#ell-tag').inner_text(), '双曲线')
        self.assertEqual(self.page.locator('#ell-comb-label').inner_text(), 'PF₁ − PF₂')
        self.assertEqual(self.page.locator('#ell-ecc').inner_text(), '1.30')
        self.assertEqual(self.page.locator('#ell-e').evaluate('x => x.value'), '1.3')
        self.assertEqual(self.page.locator('#ell-e').get_attribute('min'), '1.1')
        self.assertEqual(self.page.locator('#ell-e').get_attribute('max'), '1.6')
        self.assertEqual(self.page.locator('#ell-pf1').inner_text(), '2.466')
        self.assertEqual(self.page.locator('#ell-pf2').inner_text(), '0.466')
        self.assertEqual(self.page.locator('#ell-comb').inner_text(), '2.000')
        self.assertEqual(self.page.locator('#ell-scene .ell-curve').count(), 2)
        self.assertEqual(self.page.locator('#ell-cb').inner_text(), '1.30 / 0.831')
        # 切回椭圆：恢复 e=0.60
        self.page.locator('#ell-modes [data-emode="ellipse"]').click()
        self.assertEqual(self.page.locator('#ell-tag').inner_text(), '椭圆')
        self.assertEqual(self.page.locator('#ell-ecc').inner_text(), '0.60')
        self.assertEqual(self.page.locator('#ell-comb').inner_text(), '2.000')
        self.assertIn('senior.html#open=hs-37', self.page.locator('#related-nodes').inner_html())
        self.assertIn('开普勒', self.page.locator('#hist-people').inner_text())

    def test_new_hooks_on_classroom_nodes(self):
        cases = [
            ('primary', 'm2-01-09-composite-irregular-area', '不会算的图形', 'circle', 'p'),
            ('junior', 'm1-01-01-real-numbers', 'π 到底能不能写成分数', 'circle', 'j'),
            ('junior', 'm2-02-05-pythagoras', '每一条新边', 'circle', 'j'),
            ('junior', 'm2-01-04-propositions-proof', '凭什么说这个推导是对的', 'island', 'j'),
            ('junior', 'm3-02-03-frequency-estimate', '多打几局', 'prize', 'j'),
            ('junior', 'm1-03-01-coordinates-and-function', '一条曲线', 'tangent', 'j'),
            ('primary', 'm1-01-05-decimal-position', '一个空位，怎样变成一个数？', 'zero', 'p'),
            ('junior', 'm1-00-01-positive-negative-numbers', '欠 5 块，能不能写成一个数？', 'zero', 'j'),
            ('primary', 'm1-08-01-letters-and-equation', '不知道的数，能不能先起个名字？', 'algebra', 'p'),
            ('junior', 'm1-02-02-linear-system', '三行算式，怎样消成一个答案？', 'algebra', 'j'),
            ('junior', 'm1-02-03-quadratic-equation', '「还原与对消」，配出了平方', 'algebra', 'j'),
            ('primary', 'm2-02-06-cylinder-and-cone-volume', '球和圆柱，为什么是 2 : 3？', 'sphere', 'p'),
            ('senior', 'hs-22', '把球切成薄片，能算准吗？', 'sphere', 's'),
            ('junior', 'm1-03-02-linear-function', '一条直线，能不能写成一个式子？', 'coords', 'j'),
            ('junior', 'm1-03-04-inverse-proportion', 'xy 恒定，画出来是什么？', 'coords', 'j'),
            ('primary', 'm1-05-02-divisibility-and-prime', '质数为什么永远数不完？', 'primes', 'p'),
            ('senior', 'hs-12', '对数：把乘法变成加法？', 'logarithm', 's'),
            ('senior', 'hs-11', '2 的多少次方等于 8？', 'logarithm', 's'),
            ('senior', 'hs-21', '负数能开平方吗？', 'complex', 's'),
            ('junior', 'm1-02-04-discriminant-vieta', '判别式小于 0，就没有根吗？', 'complex', 'j'),
            ('senior', 'hs-45', '掷很多次硬币，为什么排成一口钟？', 'normal', 's'),
            ('senior', 'hs-25', '为什么「平均数」之外还要看离散', 'normal', 's'),
            ('primary', 'm4-02-01-pattern-arith-sequence-cycle', '一对兔子，一年能生多少对？', 'fibonacci', 'p'),
            ('senior', 'hs-28', '数列：后一项为什么总追着前两项？', 'fibonacci', 's'),
            ('senior', 'hs-37', '行星为什么不走圆？', 'ellipse', 's'),
            ('senior', 'hs-38', 'e 超过 1，截口变成什么？', 'ellipse', 's'),
        ]
        for stage, node, title, story_id, grade in cases:
            # 同一文档只改 #open= 不会重新走首绘路由，先断开再进，模拟新访客
            self.page.goto('about:blank')
            self.open(stage, node)
            hint = self.page.locator('.k12-history-hint')
            hint.wait_for(state='visible', timeout=5000)
            self.assertIn(title, hint.inner_text())
            self.assertEqual(hint.locator('a').get_attribute('href'),
                             'history.html#story=%s&grade=%s' % (story_id, grade))

    def test_story_anchor_links_keep_current_story(self):
        # 点「开始阅读 ↓ / 直接进入互动实验 ↓」会把 hash 改成 #reader / #hist-lab 并触发 popstate；
        # 页内锚点没有参数，不能按「无参数 → 回到手稿 01」处理。
        for sid, title in (('zero', '一个空位'), ('coords', '两个数')):
            self.page.goto('about:blank')
            self.open_history('#story=' + sid + '&grade=j')
            self.page.locator('a[href="#reader"]').first.click()
            self.page.wait_for_timeout(150)
            self.assertIn(title, self.page.locator('#hero-title').inner_text())
            self.assertEqual(self.page.locator('.hist-grade-tab.is-on strong').inner_text(), '初中版')
            self.page.locator('a[href="#hist-lab"]').first.click()
            self.page.wait_for_timeout(150)
            self.assertIn(title, self.page.locator('#hero-title').inner_text())
            # 锚点之后仍能切到别的故事
            self.page.locator('#story-nav [data-story="sphere"]').click()
            self.assertIn('球有多大', self.page.locator('#hero-title').inner_text())

    def test_mobile_dark_and_no_horizontal_overflow(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.open_history()
        self.assertLessEqual(self.page.evaluate('document.body.scrollWidth'), 390)
        self.page.locator('#side-steps [data-n="3072"]').click()
        self.assertLessEqual(self.page.evaluate('document.body.scrollWidth'), 390)
        for sid in ('prize', 'tangent', 'nightingale', 'zero', 'algebra', 'sphere', 'coords',
                    'primes', 'logarithm', 'complex', 'normal', 'fibonacci', 'ellipse'):
            self.open_history('#story=' + sid)
            self.page.wait_for_function("document.querySelector('#lab-root .hist-result-band') !== null", timeout=5000)
            self.assertLessEqual(self.page.evaluate('document.body.scrollWidth'), 390, sid)
        self.page.locator('#theme-btn').click()
        self.assertEqual(self.page.evaluate("document.documentElement.getAttribute('data-theme')"), 'dark')
        self.open('index')
        self.assertLessEqual(self.page.evaluate('document.body.scrollWidth'), 390)
        self.assertTrue(self.page.locator('#hist-banner').is_visible())


if __name__ == '__main__':
    unittest.main()
