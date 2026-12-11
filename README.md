# K-12 数学图谱整合包

把小学 / 初中 / 高中三份独立的知识图谱合成一套体系：**合则成体系，分则不断链**。

三站各自 100% 保持原有布局、配色与试验台；只在文件头尾各追加一处注入块，宿主业务代码一行未改。

## 当前状态

| 范围 | 内容 | 状态 |
|---|---|---|
| 三站接入 | 学段导航条、12 年纵贯坐标卡、跨学段快照抽屉 | 已构建 |
| 跨文件跳转 | `#open=<id>&from=<stage>:<id>` + 「← 返回 XX · 篇名」胶囊 | 已构建，实测通过 |
| 外部拓展 | 坐标卡内 Math is Fun 逐篇链接（小学 68 / 初中 77）+ 资源附录抽屉 | 已构建 |
| 中枢 | `index.html`：215 篇全域搜索 / 7 轴 × 6 级纵贯视图 / 掌握度总览 / 资源附录 | 已构建 |

全部产物由 `python build/build.py` 一条命令重建，可反复执行。

## 目录

```
src/          三份原始 HTML 的只读副本（冻结基线，已剥掉成品包自带的融合层）
patch/
  k12_ui.css        三站注入组件样式（暖石赤陶 token，选择器全部 k12- 前缀隔离）
  k12_runtime.js    三站注入运行时（导航条 / 坐标卡 / 抽屉 / 资源附录 / hash 协议）
  hub_shell.html    中枢骨架模板（__STYLE__ / __APP__ 占位）
  hub_style.css     中枢样式
  hub_app.js        中枢逻辑（搜索 / 7 轴 / 掌握度 / 资源附录，__K12__ / __CORPUS__ / __AUX__ / __RES__ 占位）
build/
  extract.py        从成品包抽取纯数据 → build/data/*.json（含骨架校验）
  strip_v4.py       把成品包还原成纯净基线：剥掉自带融合层，保留知识内容
  gen_terms.py      一次性：从三站正文抽术语表 → terms.json（数学家 / 方法名 / 定理名）
  build.py          唯一构建入口
  preview_gen.py    组件实测页（三档宽度 + 明暗，非交付物）
  data/
    k12.json           {levels, threads, items, bridges} 单一真相源
    corpus.json        检索语料（215 条，分块 ≤800 字）
    senior_aux.json    高中导读/附录 12 条（中枢速查用）
    terms.json         术语补丁 197 篇 / 1267 挂载
    mif.json           Math is Fun 逐篇链接（小学 68 / 初中 77）
    resources.json     资源附录 4 张卡（智慧教育平台 / 可汗 / GeoGebra / Math is Fun）
    inventory_*.json   三站篇目清单（kw / scene / kind 等原始字段）
dist/
  index.html       中枢（386.1 KB）
  primary.html     小学站（2694.4 KB）
  junior.html      初中站（2263.1 KB）
  senior.html      高中站（3394.4 KB）
  showcase.html    项目展示页（24.0 KB，手写，不走构建）
```

`_preview.html` 已改写到 `.tmp/`，不进 `dist/`，不会被发布出去。

## 线上地址

| 平台 | 地址 |
|---|---|
| GitHub Pages | https://ttbingo.github.io/k12-math-atlas/ |
| 展示页 | https://ttbingo.github.io/k12-math-atlas/showcase.html |
| workbuddy.host | https://k12-math-atlas.app.workbuddy.host/?sharecode=K5PTXXUQ3N |

仓库 `TTbingo/k12-math-atlas`：`main` 存源码与产物，`gh-pages` 只放 `dist/` 五份 html + `.nojekyll`。

## 构建

```bash
python build/build.py            # 全量：三站 + 中枢，并跑校验
python build/build.py --check    # 只校验现有产物，不写文件
python build/build.py --only p   # 只重建某一站（p / j / s，调试用）

# 成品包更新后（换新版数据）：
K12_PKG=成品包目录 python build/extract.py     # 重抽数据
python build/strip_v4.py                        # 重生成纯净基线
```

## 发布

`gh-pages` 用独立目录推送，不经 `main` 分支，也不碰工作区：

```bash
# 1) 源码与产物
git push origin main

# 2) 静态产物（先 cp 到独立目录再推，确保只含五份 html）
rm -rf .tmp/pages && mkdir -p .tmp/pages && cd .tmp/pages
git init -b gh-pages && git remote add origin git@github.com:TTbingo/k12-math-atlas.git
cp ../../dist/{index,primary,junior,senior,showcase}.html . && : > .nojekyll
git add -A && git commit -m "发布" && git push -f origin gh-pages
```

`.nojekyll` 必须带，否则 Pages 的 Jekyll 处理可能吞掉文件。Pages 构建约 25 秒，验证用 `curl -o /dev/null -w "%{http_code} %{size_download}"`，体积应与本地 `dist/` 完全一致。

`build.py` 的校验项：

- 注入完整性：`k12-ui` 样式、`window.K12` 数据、`k12-runtime` 运行时、学段占位已替换、无占位残留
- 外部图解：payload 内必须带 `mif`；`mif.json` 的每个键都要落在本学段 215 篇之内，链接必须 https
- 宿主完好：`const POINTS =` / `const META =` 仍在、`"bridges":[` 仍在
- 数据自检：items 215 条、corpus 215 条、每条桥的两端都存在于 items
- 关键词覆盖：三站作者手工标注的 1535 个关键词必须能在本篇语料里搜到，阈值 98%（当前 100.0%）
- 中枢：占位符全部替换、`#res-grid` 容器存在

任一失败立即中止，不产出半成品。

## 对宿主站的改动（2 处注入点，业务逻辑零改动）

1. `</head>` 之前：`<script id="k12-theme">` 预置 `data-theme`（防暗色用户白闪）+ `<style id="k12-ui">`。
2. `</body>` 之前：`<script id="k12-data">window.K12=…` + `<script id="k12-runtime">`。

详情页增强全部由运行时完成：猴补丁 `window.openDetail` + `MutationObserver` 兜底，不碰宿主的模板字符串与 `applyHashRoute`。

`window.K12` 除 `{levels, threads, items, bridges, links, stage}` 外，还带：

- `mif`：`{当前学段: {篇目 id: {u: 链接, t: 英文标题}}}`，每站只装自己学段那一份
- `res`：资源附录 4 张卡（仅小初两站打包；高中没有分年级外部题库，不挂按钮）

## 内容规模

对外展示与文案里出现的每个数字都按这张表口径，可逐项复核：

| 维度 | 数量 | 构成与口径 |
|---|---|---|
| 核心知识点 | **215** | 小学 94 / 初中 83 / 高中 38 章（导读与附录不计入分母） |
| 纵贯主线 | **7** | 铺在 6 级坐标（L1–L6）上 |
| 跨学段桥 | **186** | 小学→初中 83 / 初中→高中 93 / 小学→高中 10 |
| 互动实验台 | **90** | 小学 30（站内称「教具」）/ 初中 30 / 高中 30，各站 `LAB_META` 或 `SENIOR_LABS` 逐条计数 |
| 分级例题 | **1575** | 小学 687 / 初中 262 / 高中 626 |
| 原创配图 | **690** | 小学 114 / 初中 84 / 高中 492 |
| 外部图解与测验 | **145** | Math is Fun，小学 68 / 初中 77（高中无挂载） |
| 术语 | **149** 词 | 197 篇命中、1267 条挂载 |
| 公式速查 | **391** 行 / 1017 表达式 | 高中附录 A，38 章表体行；行内 `math-inl` 共 1017 个 |
| 权威资源入口 | **4** | 智慧教育平台 / 可汗 / GeoGebra / Math is Fun |

口径说明：

- **例题**：小初取 `POINTS[].ex` 数组条数；高中取正文 `<strong>例 N</strong>` 标记数（仅 38 章正文，导读与附录不计）。
- **配图**：小初取 `POINTS[].md` 槽位数（即每篇实际渲染出的图）；高中取正文 `<figure>` 数，与 `META.chapters[].svgs` 合计一致（492）。
- **初中 84 而非站内标题的 87**：`MEDIA_SVGS` 共有 87 张，其中 `map-algebra` / `map-geometry` / `map-statistics` 三张是知识地图，未挂到任何篇目，故实际挂载 84 张。
- **高中 38 章而非站内标题的 50 篇**：高中站含 38 章正文 + 7 篇导读 + 3 篇附录 + 2 篇说明，共 50 个页面；中枢与展示页统一用「38 章」表示核心知识点。

## 数据层

6 级纵贯坐标（`levels`）：小学 1–3 / 小学 4–6 / 初中 7 年级 / 初中 8–9 年级 / 高中必修 / 高中选必。

7 条纵贯轴（`threads`），215 篇全部有归属：

| 轴 | L1 | L2 | L3 | L4 | L5 | L6 | 合计 |
|---|---|---|---|---|---|---|---|
| 数的扩充轴 | 14 | 9 | 8 | 0 | 1 | 0 | 32 |
| 代数与方程轴 | 12 | 8 | 14 | 7 | 2 | 0 | 43 |
| 函数与变化轴 | 0 | 3 | 2 | 8 | 9 | 2 | 24 |
| 平面与解析几何轴 | 6 | 7 | 5 | 27 | 3 | 6 | 54 |
| 空间立体几何轴 | 2 | 4 | 1 | 1 | 2 | 2 | 12 |
| 统计与概率轴 | 2 | 4 | 2 | 7 | 2 | 4 | 21 |
| 逻辑、计数与建模轴 | 5 | 18 | 1 | 0 | 2 | 3 | 29 |
| 合计 | 41 | 53 | 33 | 50 | 21 | 17 | 215 |

桥接 186 条：小学→初中 83、初中→高中 93、小学→高中 10。平均每篇 1.73 条直接关联。

轴分布的不对称是知识点本身的结构，不是漏挂：平面与解析几何轴 L4 有 27 篇（初中全等/相似/圆/锐角三角比集中期），L6 仅 6 篇；数的扩充轴 L4、L6 为空（实数运算与复数几何意义各归 L5）。

## 锚点协议

```
#open=<id>&from=<stage>:<id>
```

- `open`：目标篇目 id（兼容带前缀写法 `p:xxx`，运行时自动剥前缀）
- `from`：来源篇目，决定「← 返回 XX · 篇名」胶囊的去向
- 快照抽屉的「打开完整精讲」按钮即按此格式生成链接，三份文件同目录即可直达

`file://` / `blob:` 场景下跨文件导航会给出明确提示，而不是死链。

## 体积

| 文件 | 纯净基线 | 产物 | 增量 |
|---|---|---|---|
| primary.html | 2488.0 KB | 2694.4 KB | +206.4 KB |
| junior.html | 2054.8 KB | 2263.1 KB | +208.3 KB |
| senior.html | 3199.6 KB | 3394.4 KB | +194.8 KB |
| index.html | 340.0 KB | 386.1 KB | +46.1 KB |

单站增量约占 6%–10%，全部是内嵌数据（215 篇快照 + 186 桥 + 7 轴 + 本学段外部图解）与运行时，无外部请求：单文件拷到手机，抽屉内容仍然完整可读。

中枢多出的 46.1 KB 换来：关键词覆盖从 37.6% 补到 100%、高中导读/附录 12 条可搜（标「速查」）、片段不再切在词中间、资源附录区块。

## 已知边界

- **小学只有 8 篇有直达高中的桥**，其余 86 篇到初中为止；已用「本轴最高落点」胶囊给 181/215 篇补了直跳本轴最高层（多为 L5/L6）的入口，剩下 34 篇要么本就是各自轴的顶点，要么该落点已在既有桥里、不重复出按钮。
- **跨学段区块不是每篇都有，这是学段位置决定的**：向下溯源（有更早学段的前置）覆盖 78 篇 = 初中 40 + 高中 38，小学作为最低学段为 0；向上延伸（有更晚学段的后续）覆盖 169 篇 = 小学 87 + 初中 82，高中作为最高学段为 0；7 篇小学独立专题（找次品、植树、量与计量、时间、质量温度速度、人民币、数字编码）两者皆无，坐标卡会明说「这是本级独立专题」。
- **公式速查有两个口径**：附录 A 表格共 **391 行**（38 章 × 表体行），行内数学表达式共 **1017 个**（站内标题「1017 条」按表达式计）。对外说「条」时须注明是行还是表达式。
- **外部图解只覆盖 145 篇**（小学 68 + 初中 77），其余篇目坐标卡里不出现这一行；这是原作者挂载的边界，不做自动补位。
- **`_preview.html` 不是交付物**，已改写到 `.tmp/`；`dist/` 只留五份可发布文件。
- **高中正文以 gzip/Base64 打包**（`BODIES_GZ_B64`）；抽取脚本用 `zlib.decompress(raw, 16 + zlib.MAX_WBITS)` 解压，只读不改原文。
- **语料做了清洗**：`[[别名]]` 与图槽位 id（`circletan` 之类英文串）会从检索片段中剔除，避免搜出无意义字符串。
- **基线来源**：`src/` 由 `strip_v4.py` 从成品包还原，只删「自带融合层」（`k12-fusion-css` / `k12-fusion-js`）与 `MIF_LINKS`，知识内容（含初中新增 12 个实验台、小学人教版册次归并）原样保留。
