# -*- coding: utf-8 -*-
"""发布后双端核验：本地 dist 与两个线上入口逐页 md5 比对。

    python build/verify_live.py               两端六页全查（Pages 不一致会等部署）
    python build/verify_live.py --no-wait     不等待 Pages 部署，只查一次
    python build/verify_live.py --only gh     --only wb  只查一端

为什么要有这个脚本
------------------
两个坑反复吃掉过时间，每次都靠手工排查：
1. GitHub Pages 带 `Cache-Control: max-age=600`，发布后 10 分钟内可能读到旧版，
   靠肉眼看体积又容易被骗——215→216、94→95 这种同位替换，文件大小一模一样
   （2026-12-14 就因此把旧版当成了新版）。
2. workbuddy.host 有 cookie 门禁，直访 `/primary.html` 返回 403，
   必须先开首页（带 sharecode）种下 `__wb_rsc`，同会话内子页才通。

所以核验统一成一条命令：G 站每个 URL 都带 `?v=<时间戳>` 绕缓存，
workbuddy 先走首页取 cookie，最后比 md5 而不是比大小。
退出码非 0 表示有页面没对上。
"""
import hashlib
import http.cookiejar
import io
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, 'dist')

GH = 'https://ttbingo.github.io/k12-math-atlas/'
WB = 'https://k12-math-atlas.app.workbuddy.host/'
WB_SHARE = 'K5PTXXUQ3N'
PAGES = ('index.html', 'primary.html', 'junior.html', 'senior.html', 'history.html',
         'showcase.html')

UA = 'Mozilla/5.0 (compatible; k12-verify/1.0)'


def fetch(url, opener=None, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    op = opener or urllib.request.build_opener()
    with op.open(req, timeout=timeout) as r:
        return r.read()


def md5(b):
    return hashlib.md5(b).hexdigest()


def local(path):
    p = os.path.join(DIST, path)
    return io.open(p, 'rb').read() if os.path.exists(p) else None


def gh_bytes(page, tries, wait):
    """Pages 有约 25 秒部署延迟，不一致时给几轮机会。抓取失败返回 None。"""
    stamp = int(time.time())
    last = None
    for i in range(tries):
        url = '%s%s?v=%d' % (GH, page, stamp + i)
        try:
            last = fetch(url)
        except urllib.error.HTTPError as e:
            last = ('HTTP %d' % e.code).encode()
        except urllib.error.URLError:
            last = None
        if last is not None and local(page) is not None \
                and md5(last) == md5(local(page)):
            return last
        if i + 1 < tries:
            print('    %s 未就绪，%d 秒后重试…' % (page, wait))
            time.sleep(wait)
    return last


def wb_opener():
    """先开首页种 cookie，否则子页 403。首页取不到就返回 None。"""
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    try:
        fetch('%s?sharecode=%s' % (WB, WB_SHARE), op)
    except (urllib.error.URLError, OSError):
        return None
    return op


def wb_bytes(page, op):
    try:
        return fetch(WB + page, op)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            try:
                return fetch('%s%s?sharecode=%s' % (WB, page, WB_SHARE), op)
            except urllib.error.HTTPError as e2:
                return ('HTTP %d' % e2.code).encode()
            except urllib.error.URLError:
                return None
        return ('HTTP %d' % e.code).encode()
    except urllib.error.URLError:
        return None


def main(argv):
    only_gh = '--only' in argv and argv[argv.index('--only') + 1] == 'gh'
    only_wb = '--only' in argv and argv[argv.index('--only') + 1] == 'wb'
    wait = 0 if '--no-wait' in argv else 10
    tries = 1 if wait == 0 else 5

    print('线上核验（md5 比对本地 dist，G 站带 ?v= 绕缓存）')
    print('  %-14s %-12s %-10s %-10s' % ('页', '本地', 'GitHub', 'workbuddy'))
    fails, net = [], []

    wb = wb_opener() if not only_gh else None
    if not only_gh and wb is None:
        net.append('workbuddy 首页取不到（网络不通或门禁异常）')
    for page in PAGES:
        b = local(page)
        if b is None:
            print('  %-14s 本地缺文件' % page)
            fails.append('%s 本地不存在' % page)
            continue
        m = md5(b)
        gh_res = wb_res = '—'
        if not only_wb:
            got = gh_bytes(page, tries, wait)
            if got is None:
                gh_res = '网络错误'
                net.append('%s GitHub 取不到' % page)
            else:
                gh_res = '一致' if md5(got) == m else '不一致(%d B)' % len(got)
                if gh_res != '一致':
                    fails.append('%s GitHub 不一致：本地 %d B，线上 %d B'
                                 % (page, len(b), len(got)))
        if not only_gh:
            got = wb_bytes(page, wb) if wb is not None else None
            if got is None:
                wb_res = '网络错误'
                net.append('%s workbuddy 取不到' % page)
            else:
                wb_res = '一致' if md5(got) == m else '不一致(%d B)' % len(got)
                if wb_res != '一致':
                    fails.append('%s workbuddy 不一致：本地 %d B，线上 %d B'
                                 % (page, len(b), len(got)))
        print('  %-14s %-12s %-10s %-10s' % (page, m[:10], gh_res, wb_res))

    print('')
    if net:
        print('~~ 网络侧 %d 项没取到（本机到线上链路抖动，不代表内容不一致）：' % len(net))
        for x in net:
            print('   -', x)
    if fails:
        print('!! %d 页内容没对上：' % len(fails))
        for x in fails:
            print('   -', x)
        print('提示：Pages 刚推完可能还在部署（约 25 秒）；三站导航没变时体积相同属正常，'
              '以 md5 为准。')
        return 1
    if net:
        print('内容能取到的页全部一致；没取到的页请稍后重跑。')
        return 2
    print('两端六页与本地逐字节一致。')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
