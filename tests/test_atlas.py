"""浏览器回归。运行 python -m unittest discover -s tests -v。"""
import json
import unittest
import test_p0


class AtlasFeatures(test_p0.BrowserCase):
    def test_circle(self):
        self.open('primary', 'm2-01-11-circle-circumference-and-area')
        for n in (4, 8, 16, 32):
            self.page.locator(f'[data-cn="{n}"]').click()
            pieces = self.page.locator('#lab-svg path')
            self.assertEqual(pieces.count(), 2*n)
            self.assertEqual(pieces.evaluate_all('(paths) => new Set(paths.map(p=>p.getAttribute("d"))).size'), 1)
            self.assertIn('A68 68', pieces.first.get_attribute('d'))
            self.assertTrue(pieces.evaluate_all("""paths => paths.every(p => {
              const {a,b,c,d} = p.transform.baseVal.consolidate().matrix;
              return Math.abs(a*d-b*c-1)<1e-6;
            })"""))
        self.page.locator('#btn-co').click()
        self.assertEqual(pieces.count(), 32)

    def test_functions(self):
        self.open('junior', 'm1-03-04-inverse-proportion')
        count = self.page.evaluate("""() => {
          const set = SET_RANGE;
          let count=0;
          for (const k of document.querySelectorAll('[data-ik]')) {
            k.click();
            for (let x=1;x<=5;x+=0.25) {
              set('ix',x);
              const dot=document.querySelector('#lab-svg circle').getBBox();
              if (dot.y<0 || dot.y+dot.height>230 ||
                  !document.querySelector('#lab-svg').textContent.includes('P('+x.toFixed(2)+', '+
                    (+k.dataset.ik/x).toFixed(2)+')')) return [x,k.dataset.ik];
              count++;
            }
          }
          return count;
        }""".replace('SET_RANGE', test_p0.SET))
        self.assertEqual(count, 85)
        # 同一站连续深链按真实用户路径换一次文档加载，避免同文档 hash 导航与宿主路由竞争。
        self.page.close()
        self.setUp()
        self.open('junior', 'm1-03-05-quadratic-function')
        self.page.evaluate('() => {const set=' + test_p0.SET + ";set('qa',0)}")
        self.assertIn('常函数', self.page.locator('#lab-out').inner_text())
        self.assertEqual(self.page.locator('#l-qa').inner_text(), '0')

    def test_conditions(self):
        self.open('senior', 'hs-48')
        self.page.wait_for_selector('#detail-body table tr td', timeout=6000)
        cells = self.page.locator('#detail-body table tr td:nth-child(2)').all_text_contents()
        self.assertEqual(len(cells), 391)
        corrections = json.loads((test_p0.DIST.parent/'build/data/formula_conditions.json').read_text(encoding='utf-8'))
        for condition in corrections.values():
            self.assertIn(condition, cells)
        self.assertFalse(any(x.startswith('同上') for x in cells))

    def test_search(self):
        self.open('index')
        for word, first, excluded in [('复数','第 17 章','1~20'), ('方差','离散程度','因式分解'),
                                      ('标准差','离散程度','差倍'), ('勾股定理','直角三角形','无此项')]:
            self.page.fill('#global-search', word)
            self.page.wait_for_function('word => srState.query === word', arg=word, timeout=3000)
            if self.page.locator('#sr-more').count():
                self.page.locator('#sr-more').click()
            results = self.page.locator('#search-results [data-snap] .sr-t').all_inner_texts()
            self.assertIn(first, results[0])
            self.assertNotIn(excluded, ''.join(results))

    def test_senior_body_search_and_return(self):
        self.open('index')
        self.page.locator('#global-search').fill('过某点的切线')
        self.page.locator('.sr-body a[href*="open=hs-30"]').click()
        hit = self.page.locator('#detail-body .k12-search-hit')
        hit.wait_for()
        self.assertIn('过某点的切线', hit.inner_text())
        self.assertEqual(self.page.evaluate('STATE.detailId'), 'hs-30')
        self.page.get_by_role('button', name='← 返回总览').click()
        self.assertEqual(self.page.locator('#global-search').input_value(), '过某点的切线')

    def test_grade_return(self):
        self.page.route('https://atlas.test/k12-math-atlas/',
                        lambda route: route.fulfill(path=test_p0.DIST / 'index.html'))
        self.page.goto('https://atlas.test/k12-math-atlas/')
        self.page.locator('[data-g="4"]').click()
        self.page.locator('[data-t="上"]').click()
        self.page.locator('.gf-item').first.click()
        self.page.get_by_role('button', name='查看原文').click()
        self.page.get_by_role('button', name='← 返回总览').click()
        self.assertEqual(self.page.locator('[data-g="4"].is-on').count(), 1)
        self.assertEqual(self.page.locator('[data-t="上"].is-on').count(), 1)

    def test_cross_stage_round_trip(self):
        self.open('index')
        query = '万以内加减法的笔算'
        self.page.locator('#global-search').fill(query)
        self.page.locator('[data-snap="p:m1-06-08-add-sub-10000-written"]').first.click()
        self.page.get_by_role('button', name='查看原文').click()
        for link in ('j:m1-05-05-integral-add-subtract', 's:hs-30'):
            self.page.locator(f'[data-k="{link}"]').click()
            self.page.get_by_role('button', name='查看原文').click()
        for stage in ('junior', 'primary', 'index'):
            self.page.locator('.k12-back.is-on').click()
            self.page.wait_for_url(lambda url: url.split('#')[0].endswith(f'/{stage}.html'))
        self.assertEqual(self.page.locator('#global-search').input_value(), query)
        self.assertTrue(self.page.locator('#dr-panel.is-open').is_visible())

    def test_mobile_print_and_external_resources(self):
        self.page.set_viewport_size({'width': 320, 'height': 720})
        self.open('index')
        self.page.get_by_role('link', name='外部学习资源').click()
        links = self.page.locator('#res-grid a').evaluate_all('(links) => links.map(link => link.href)')
        for provider in ('basic.smartedu.cn', 'khanacademy.org', 'geogebra.org', 'mathsisfun.com'):
            self.assertTrue(any(provider in url for url in links), provider)

        self.open('primary', 'm2-01-11-circle-circumference-and-area')
        self.page.locator('.k12-ext-a').wait_for()
        self.assertEqual(self.page.locator('.k12-ext-a').count(), 1)
        self.assertIn('mathsisfun.com', self.page.locator('.k12-ext-a').get_attribute('href'))
        self.page.locator('#k12-res-btn').click()
        self.page.get_by_role('dialog', name='精选免费学习资源附录').wait_for()
        self.page.locator('.k12-dr-x').click()

        self.page.evaluate("() => { window.printCalls = 0; window.print = () => window.printCalls++; }")
        self.page.locator('[data-tool="print"]').click()
        self.assertEqual(self.page.evaluate('window.printCalls'), 1)
        self.page.get_by_role('dialog').get_by_text('打印讲义', exact=True).wait_for()
        self.page.get_by_text('Android 的 Chrome', exact=False).wait_for()
        self.page.locator('.k12-dr-x').click()
        self.page.locator('#print-card-btn').click()
        self.assertEqual(self.page.evaluate('window.printCalls'), 2)
        self.page.get_by_role('dialog').get_by_text('打印讲义', exact=True).wait_for()

    def test_mobile(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        for site, topic in [('primary','m2-01-11-circle-circumference-and-area'),
                            ('junior','m1-03-04-inverse-proportion'), ('senior','hs-03')]:
            self.open(site)
            self.assertLessEqual(self.page.evaluate('document.body.scrollWidth'),390)
            self.assertFalse(self.page.locator('#mobile-toc-bar').is_visible())
            self.open(site, topic)
            self.page.locator('.k12-enlarge:visible').first.click(timeout=5000)
            self.page.locator('.k12-viewer-tools [data-action="in"]').click()
            self.assertIn('150%', self.page.locator('.k12-viewer-tools').inner_text())
            self.page.keyboard.press('Escape')
            self.assertFalse(self.page.locator('.k12-viewer').is_visible())


if __name__ == '__main__':
    unittest.main()
