# -*- coding: utf-8 -*-
"""把 Three.js 最小子集打成离线 IIFE 并生成 gzip+base64 资产。

    python build/bundle_three.py

依赖 esbuild 与 three 只装在 .tmp/three-build（不进版本库、不进产物）：
    cd .tmp/three-build && npm init -y && npm install --no-audit --no-fund three@0.188.0 esbuild
产物 patch/three_iife.b64 为受控资产，随站点注入，运行时按需解压执行；
同时把 patch/k12_3d.js 压缩为 patch/k12_3d.min.js，控制单站体积增量。
"""
import base64
import gzip
import io
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TMP = os.path.join(ROOT, '.tmp', 'three-build')
ESBUILD_JS = os.path.join(TMP, 'node_modules', 'esbuild', 'bin', 'esbuild')
LICENSE = os.path.join(TMP, 'node_modules', 'three', 'LICENSE')
OUT_JS = os.path.join(TMP, 'three_iife.js')
OUT_B64 = os.path.join(ROOT, 'patch', 'three_iife.b64')
SRC_3D = os.path.join(ROOT, 'patch', 'k12_3d.js')
OUT_3D = os.path.join(ROOT, 'patch', 'k12_3d.min.js')
OUT_NOTICE = os.path.join(ROOT, 'patch', 'THREE_NOTICE.txt')


def main():
    if not os.path.isfile(ESBUILD_JS):
        raise SystemExit('缺少构建期依赖 esbuild，请先执行：\n'
                         '  cd .tmp/three-build && npm init -y && '
                         'npm install --no-audit --no-fund three@0.188.0 esbuild')
    # esbuild 从入口文件所在目录向上解析 node_modules；临时副本放在 TMP 内
    entry = os.path.join(TMP, 'entry.js')
    shutil.copyfile(os.path.join(HERE, 'three_entry.js'), entry)
    subprocess.check_call([
        'node', ESBUILD_JS, entry,
        '--bundle', '--minify', '--format=iife', '--target=es2019',
        '--legal-comments=none', '--outfile=' + OUT_JS
    ])
    raw = io.open(OUT_JS, 'rb').read()
    gz = gzip.compress(raw, 9)
    b64 = base64.b64encode(gz)
    io.open(OUT_B64, 'wb').write(b64)
    subprocess.check_call([
        'node', ESBUILD_JS, SRC_3D,
        '--minify', '--format=iife', '--target=es2019', '--outfile=' + OUT_3D
    ])
    if os.path.isfile(LICENSE):
        head = ('Three.js 0.188.0 (MIT) — 离线内联子集\n'
                '来源：build/three_entry.js，经 esbuild tree-shaking 打包为 IIFE，'
                'gzip+base64 内嵌于三站产物，运行时按需解压执行。\n'
                '以下为上游许可证原文：\n\n')
        io.open(OUT_NOTICE, 'w', encoding='utf-8', newline='\n').write(
            head + io.open(LICENSE, encoding='utf-8').read())
    print('three_iife: raw %.1f KB / gzip %.1f KB / b64 %.1f KB'
          % (len(raw) / 1024, len(gz) / 1024, len(b64) / 1024))


if __name__ == '__main__':
    main()
