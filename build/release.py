# -*- coding: utf-8 -*-
"""唯一发布入口（加固 1 / 审查 H1）：把「构建 → 门禁 → 推 gh-pages → 线上核验」
串成一条命令，任一步失败立即停止，避免绕过门禁发出旧版或新旧混合的六页。

    python build/release.py              全流程发布（推 gh-pages 并核验）
    python build/release.py --dry-run    只跑本地构建与全部门禁，不碰远端
    python build/release.py --no-wait    核验时不等待 Pages 部署（只查一次）

顺序与硬约束：
1. 工作区在 main 且干净（有未提交改动直接退出）；
2. 全量构建 `build.py`（不允许 --only，六页一起重建）；
3. 跑全部门禁：build --check（含 66 项对账、注入块/整页上限、底稿回源、内存重建新鲜度）、
   gen_quickref --check、export_graph --check、gen_sizes --check、patch/*.js 语法；
4. 构建后工作区仍须干净（dist / DEVELOPING / contract 必须已随源提交）；
5. HEAD 必须已推送到 origin/main（未推送先 `git push origin main`）；
6. 基于 origin/gh-pages 建临时 worktree，只放六份 html + .nojekyll，
   提交并推送；内容无变化则跳过；
7. 跑 `verify_live.py --only gh` 六页 md5 核验，不一致退出 1。

workbuddy.host 备用线路仍按既有决定单独发布，不在本脚本内。
"""
import glob
import io
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, 'dist')
WORKTREE = os.path.join(ROOT, '.tmp', 'release-ghpages')
PAGES = ('index.html', 'primary.html', 'junior.html', 'senior.html', 'history.html', 'showcase.html')
ALLOWED = set(PAGES) | {'.nojekyll'}


def run(cmd, cwd=ROOT, capture=False):
    print('$', ' '.join(cmd))
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.STDOUT if capture else None,
                       text=True)
    if capture:
        return p.returncode, (p.stdout or '').strip()
    return p.returncode, ''


def git(args, capture=True, cwd=ROOT):
    return run(['git'] + args, cwd=cwd, capture=capture)


def fail(msg, hint=''):
    print('!! ' + msg)
    if hint:
        print('   ' + hint)
    return 1


def check_repo():
    """当前分支必须是 main，工作区必须干净。"""
    rc, br = git(['rev-parse', '--abbrev-ref', 'HEAD'])
    if rc != 0 or br != 'main':
        print('!! 发布只能在 main 分支上执行（当前 %s）' % (br or '?'))
        return 1
    rc, st = git(['status', '--porcelain'])
    if rc != 0:
        print('!! git status 失败：' + st)
        return 1
    if st:
        print('!! 工作区不干净，先提交或还原后再发布：')
        for line in st.splitlines()[:12]:
            print('   ' + line)
        return 1
    return 0


def run_build_and_checks():
    py = sys.executable
    steps = [
        ('全量构建（六页一起，不允许 --only）', [py, 'build/build.py']),
        ('产物校验（结构 + 66 项对账 + 体积上限 + 底稿回源 + 内存重建新鲜度）', [py, 'build/build.py', '--check']),
        ('速查数据同步', [py, 'build/gen_quickref.py', '--check']),
        ('契约与例题最新、ID 无删除', [py, 'build/export_graph.py', '--check']),
        ('体积块与内嵌块上限', [py, 'build/gen_sizes.py', '--check']),
    ]
    for label, cmd in steps:
        print('\n== ' + label)
        rc, _ = run(cmd)
        if rc != 0:
            return fail('门禁失败：%s（exit %d）' % (label, rc))
    node = shutil.which('node')
    if not node:
        return fail('找不到 node，无法执行 patch/*.js 语法检查')
    print('\n== patch/*.js 语法检查')
    for f in sorted(glob.glob(os.path.join(ROOT, 'patch', '*.js'))):
        rc, _ = run([node, '--check', os.path.relpath(f, ROOT)])
        if rc != 0:
            return fail('语法检查失败：%s' % os.path.relpath(f, ROOT))
    print('   patch/*.js 语法通过')
    # 全量构建可能重写 DEVELOPING 体积块；若产生变化说明产物/文档尚未提交
    rc, st = git(['status', '--porcelain'])
    if st:
        print('!! 构建后工作区出现未提交变化（dist / DEVELOPING / contract 需随源提交）：')
        for line in st.splitlines()[:12]:
            print('   ' + line)
        return 1
    return 0


def check_head_pushed():
    """HEAD 必须已经在 origin/main 上，否则发布的就是未经过远端门禁的提交。"""
    rc, head = git(['rev-parse', 'HEAD'])
    if rc != 0:
        return fail('取 HEAD 失败：' + head)
    rc, out = git(['ls-remote', 'origin', 'refs/heads/main'])
    if rc != 0:
        return fail('无法访问远端 origin：' + out, '先确认网络与 ssh 配置后重试')
    remote = out.split()[0] if out else ''
    if remote != head:
        return fail('本地 HEAD 尚未推送到 origin/main（本地 %s，远端 %s）'
                    % (head[:8], remote[:8] or '无'),
                    '先 git push origin main，等 CI 通过后再发布')
    print('   origin/main 与 HEAD 一致：%s' % head[:8])
    return 0


def push_gh_pages(head):
    """基于 origin/gh-pages 建临时 worktree，只更新六份 html + .nojekyll。"""
    rc, _ = git(['fetch', 'origin', 'gh-pages'])
    if rc != 0:
        return fail('git fetch origin gh-pages 失败')
    if os.path.exists(WORKTREE):
        git(['worktree', 'remove', '--force', WORKTREE])
    if os.path.exists(WORKTREE):
        shutil.rmtree(WORKTREE, ignore_errors=True)
    git(['worktree', 'prune'])
    rc, out = git(['worktree', 'add', '--detach', WORKTREE, 'origin/gh-pages'])
    if rc != 0:
        return fail('建立 gh-pages worktree 失败：' + out)
    try:
        rc, tracked = git(['ls-files'], cwd=WORKTREE)
        extra = sorted(set(tracked.splitlines()) - ALLOWED)
        if extra:
            return fail('gh-pages 里有预期之外的文件：%s' % extra,
                        'gh-pages 只应含六份 html 与 .nojekyll，先人工清理分支')
        for name in PAGES:
            src = os.path.join(DIST, name)
            if not os.path.exists(src):
                return fail('缺产物 dist/%s' % name)
            shutil.copyfile(src, os.path.join(WORKTREE, name))
        nojekyll = os.path.join(WORKTREE, '.nojekyll')
        if not os.path.exists(nojekyll):
            io.open(nojekyll, 'w', encoding='utf-8').close()
        rc, _ = git(['add', '-A'], cwd=WORKTREE)
        if rc != 0:
            return fail('git add 失败')
        rc, staged = git(['status', '--porcelain'], cwd=WORKTREE)
        if not staged.strip():
            print('   gh-pages 六页与 dist 已一致，跳过提交与推送')
            return 0
        print('   变更：' + ', '.join(sorted({ln[3:] for ln in staged.splitlines()})))
        rc, out = git(['commit', '-m', '发布 %s' % head[:8]], cwd=WORKTREE, capture=False)
        if rc != 0:
            return fail('gh-pages 提交失败')
        rc, out = git(['push', 'origin', 'HEAD:refs/heads/gh-pages'], cwd=WORKTREE, capture=False)
        if rc != 0:
            return fail('gh-pages 推送失败（远端可能已前进，需人工检查）')
        return 0
    finally:
        git(['worktree', 'remove', '--force', WORKTREE])
        git(['worktree', 'prune'])


def main(argv):
    dry_run = '--dry-run' in argv
    no_wait = '--no-wait' in argv

    print('== 1/6 仓库状态')
    if check_repo():
        return 1
    print('\n== 2/6 全量构建与全部门禁')
    if run_build_and_checks():
        return 1
    if dry_run:
        print('\n--dry-run：本地构建与门禁全部通过，未触碰远端（跳过推送与线上核验）')
        return 0

    print('\n== 3/6 远端 main 状态')
    if check_head_pushed():
        return 1

    rc, head = git(['rev-parse', '--short', 'HEAD'])
    head = head.strip()

    print('\n== 4/6 推送 gh-pages')
    if push_gh_pages(head):
        return 1

    print('\n== 5/6 线上核验（GitHub Pages）')
    cmd = [sys.executable, 'build/verify_live.py', '--only', 'gh']
    if no_wait:
        cmd.append('--no-wait')
    rc, _ = run(cmd)
    if rc != 0:
        return fail('线上核验未通过（exit %d）' % rc,
                    'Pages 可能仍在部署，稍后重跑：python build/verify_live.py --only gh')

    print('\n== 6/6 发布完成：gh-pages 六页与 dist 逐字节一致（%s）' % head)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
