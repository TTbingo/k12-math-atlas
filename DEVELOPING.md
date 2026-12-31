# 开发与构建

README 只讲产品；这份文档讲怎么改、怎么发、怎么校验。

## 四层结构

```
src/     三份学段 HTML 的知识内容源（已剥掉成品包自带的融合层）
patch/   注入模块（样式 / 运行时 / 中枢骨架与逻辑）
build/   Python 构建管线 + 数据真相源
dist/    产物：六份自包含 HTML，可直接发布（五份应用页面 + 手写展示页）
```

改例题、答案、图注或 SVG 走 `src/`（重建 `dist/`，不手改产物）；改宿主融合层行为走 `patch/`；改结构数据走 `build/data/`；要换整包基线，重跑 `extract.py` + `strip_v4.py`。`.gitattributes` 固定 `assets/gen.py`、`src/*.html`、`dist/*.html`、`contract/*.json` 为 LF；Windows 上 `core.autocrlf=true` 会检出 CRLF，导致 `gen.py` 哈希与纯净基线体积对账失败，须归一化 LF 并 `git add --renormalize` 刷新索引（无内容变更）。

### 宿主修正与浏览器回归

`build/host_fixes.py` 在内存中修正冻结基线的植树、函数绘图和单站进度导入逻辑。换基线时每个替换位置必须唯一，若上游已修复则移除相应补丁。中枢导入逻辑在 `patch/hub_app.js`。中枢显示备份差异，可在当前页面撤回本次恢复。发生后续修改时会拒绝覆盖新记录。覆盖已有记录前会提示确认，并将最近一次原值保存在本地存储。中枢使用 `k12_progress_before_import`（按 p/j/s 保存原始字符串或 null），小学与初中使用原键加 `_before_import`。

小初正文搜索见 `patch/stage_search.js`，高中正文搜索见 `patch/senior_search.js`。总览先用内嵌知识点索引，再按需读取同源三学段 HTML 的正文数据，不复制题库。直接打开本地文件时，浏览器限制跨文件读取，仍可带关键词进入各学段搜索。

构建后运行 `python -m unittest discover -s tests -v`。测试依赖 Python Playwright 和 Chromium，可用 `python -m pip install playwright` 和 `python -m playwright install chromium` 安装。测试拦截页面请求读取本地 dist，使用独立浏览器上下文。

公式的独立条件维护在 `build/data/formula_conditions.json`，按高中公式稳定 ID 覆盖附录 A 和速查条件。小初条件维护在 `glossary_pj.json`。先执行 `python build/gen_quickref.py`，再执行 `python build/export_graph.py` 和全量构建。圆面积扇形绘制见 `patch/circle_lab.js`。

## 目录

```
patch/
  k12_ui.css        三站注入组件样式（暖石赤陶 token，选择器全部 k12- 前缀隔离）
  k12_runtime.js    三站注入运行时（导航条 / 坐标卡 / 抽屉 / 资源附录 / hash 协议）
  shared_qr.js      共享层：速查同义词表（中枢与三站同一份）
  hub_shell.html    中枢骨架模板（__STYLE__ / __SHARED__ / __APP__ 占位）
  hub_style.css     中枢样式
  hub_app.js        中枢逻辑（搜索 / 7 轴 / 掌握度 / 资源附录，__K12__ / __CORPUS__ / __AUX__ / __RES__ 占位）
  history_shell.html 数学文明史骨架模板（__STYLE__ / __APP__ 占位）
  history_style.css  数学文明史「发现手稿」视觉（独立暖纸 token，不继承宿主站样式）
  history_app.js    数学文明史运行时（分段阅读 / 十六套互动发现现场 / 人物小传 / 出处 / 本地遇见记录）
build/
  extract.py        从成品包抽取纯数据 → build/data/*.json（含骨架校验）
  strip_v4.py       把成品包还原成纯净基线：剥掉自带融合层，保留知识内容
  gen_terms.py      一次性：从三站正文抽术语表 → terms.json
  gen_quickref.py   一次性：从高中附录 A/B 抽公式与术语 → quickref.json（换基线后重跑）
  build.py          唯一构建入口
  preview_gen.py    组件实测页（三档宽度 + 明暗，非交付物）
  data/
    k12.json           {levels, threads, items, bridges} 单一真相源
    corpus.json        检索语料底稿（216 条，分块 ≤800 字）；构建时由 build_corpus() 并入各篇 kw 与 terms.json 词条后才是产物内嵌语料（幂等，可复算）
    senior_aux.json    高中导读/附录 12 条（中枢速查用）
    terms.json         术语补丁 149 词 / 1055 条有效关联（197 篇含 11 条导读附录悬空）
    glossary_pj.json   小学/初中整理表：44 公式 + 59 术语（外部整理稿，nodes 已逐条核对）
    glossary_extra.json 146 条术语独立定义（defn / use / cat），补齐全站 205/205
    quickref.json      速查抽屉数据：435 行公式 + 205 条术语（gen_quickref.py 生成）
    mif.json           Math is Fun 逐篇链接（小学 68 / 初中 77）
    resources.json     资源附录 4 张卡
    history.json       数学文明史数据：四类来源标记、37 位人物、16 个旗舰故事（每则含三学段正文、时间轴、教学相遇点 hooks 与互动实验讲解）、90 条出处；第 06 则含 24 个月逐月 mortality 底表
    inventory_*.json   三站篇目清单（kw / scene / kind 等原始字段）
dist/
  index.html       中枢
  primary.html     小学站
  junior.html      初中站
  senior.html      高中站
  showcase.html    项目展示页（手写，不走构建）
  history.html     数学文明史（构建生成，自包含离线页）
.github/workflows/
  check.yml        CI：全量构建 + 结构校验 + 文案对账 + LaTeX 残留拦截 + 产物新鲜度（git diff --exit-code）
```

`_preview.html` 固定输出到 `.tmp/`，不进 `dist/`、不会被发布。

## 构建

```bash
python build/build.py            # 全量：三站 + 中枢 + 数学文明史，并跑校验
python build/build.py --check    # 只校验现有产物，不写文件（含文案对账）
python build/build.py --only p   # 只重建某一站（p / j / s，调试用）
python build/check_copy.py       # 只跑对外文案数字对账（见下）

# 成品包更新后（换新版数据）：
K12_PKG=成品包目录 python build/extract.py     # 重抽数据
python build/strip_v4.py                        # 重生成纯净基线
python build/gen_terms.py                       # 重抽术语补丁
python build/gen_quickref.py                    # 重抽速查数据（205 词 / 435 行）
```

任一校验失败立即中止，不产出半成品。

校验项：

- 注入完整性：`k12-ui` 样式、`window.K12` 数据、`k12-runtime` 运行时、学段占位已替换、无占位残留
- 外部图解：payload 内必须带 `mif`；`mif.json` 的每个键都落在本学段 216 篇之内，链接必须 https
- 宿主完好：`const POINTS =` / `const META =` 仍在、`"bridges":[` 仍在
- 数据入口不变量（`load_k12()`，构建与 `--check` 共用）：节点 `k` 唯一且 `k=st:id`、`lv` 落在本学段域（p 0/1、j 2/3、s 4/5）、`th` 指向真实主题轴、`t/v/s/e` 非空字符串；桥两端存在、`rel` 在四类枚举内、方向学段严格递增（p<j<s，故无环）、无自环、无重复对、`why` 非空。错误一次列全（最多 20 条摘要）再退出 1
- 数学史数据（`load_history()`，构建与 `--check` 共用）：四类来源标记必须齐全；人物、故事、每则故事的时间轴只能引用已登记出处，故事挂接的知识节点必须存在；人物小传与三学段正文非空，正文去空白后分别控制在 80–150 / 150–300 / 300–600 字。互动实验标为「情境改编」，与史料记载、学术研究分开显示
- 产物新鲜度（`check_fresh()`，加固 3 / 审查 H1）：`--check` 复用 `build_site()` / `build_hub()` / `build_history()` 在内存里重建三站、中枢与数学文明史（不写盘），与 `dist/` 六页逐字节比对；数据 / 桥 / 速查 / CSS / 运行时 / 3D / 注入脚本 / 历史数据任何一处陈旧即判红（`showcase.html` 是手写页，不参与）
- 数据自检：items 216 条、corpus 216 条；**检索语料由 `build_corpus()` 重建并与产物比对（R13）**：`corpus.json` 是底稿，产物内嵌的语料是底稿并入 216 篇 `kw`（+1692 词）与 `terms.json` 补丁后的派生结果，`--check` 与构建走同一个函数重建，再与 `dist/index.html` 内嵌 `CORPUS` 逐字比对（改 inventory kw / terms.json 忘了重建 dist 即判红）
- 实验台映射（`check_lab_maps()`，R13）：`k12.json` 的 `lab` 是 0/1 引用标记（不是套数）——小初逐篇等于源页 `POINTS[].lab` 非空（非空值须 ∈ `LAB_META` 键、每个键至少被一篇引用无孤儿），高中逐章等于 30 套实验台 `chapters` 的覆盖（38/38）；当前 lab=1 共 195 篇/章（小学 74 + 初中 83 + 高中 38），对应 90 套实验台
- 内嵌块与整页体积上限（`gen_sizes.py`，R13/M4）：从四份站点 dist 实测 3D 内核 b64 / 3D min / quickref / 三站 k12-data / 中枢内联脚本，逐项写入 DEVELOPING 体积块并设上限（200 / 60 / 270 / 460 / 780 KB；含第三维检索索引）；另给六个产物设整页上限（3500 / 2950 / 4200 / 860 / 260 / 32 KB，审查 M4）。应存在的块缺失或解析失败直接判红（不再静默记 0 放行），超限退出 1，内嵌块超限触发即评估 R18「在线版外置 / 离线版内联」
- 关键词覆盖与底稿回源（审查 M1）：覆盖率量「补词前」底稿 `corpus.json`（当前 1794 个手工 kw 命中 703 = 39.2%，下限 35%）——`build_corpus()` 已并入全部 kw 的派生语料恒为 100%，不再当门禁；另查底稿键与 216 篇一一对应、每篇非空、底稿段落在对应 `src` 正文里能找到的比例 ≥ 85%（当前 88.1%，差的是分数/根式被抽成扁平数字的片段）。两项都在 `--check` 与全量构建执行
- 中枢：占位符全部替换、`#res-grid` 容器存在
- 文案数字对账（`check_copy.py`，已挂进上面两条校验命令）：README、`assets/gen.py`、`patch/hub_shell.html` 的 30 项对外数字 + 源页封皮（title/徽章/副标题的篇数·原图·实验台）+ 展示墙 8 张卡 + 契约文档体积，逐一回 `build/data` / `src` 真相源现算核对（共 69 项：另含桥 `rel` 分布 138/29/20/9 与本轴最高落点 182/34、README 离线体积与 DEVELOPING 体积表；另含契约文档对齐：契约 JSON 实际出现的每个字段都须在 `contract/README.md` 写明、`schema` 主版本与三份文件一致；文案红线：展示页禁「算早/算晚」、中枢 `details#thread-fold` 不得带 `open`；术语分学段：小学可见定义不得出现初高中专有词、含 `p` 的分义词必须有 `p` 档）。每条规则**零匹配判红**、同一写法后一处数字写错也判红（`finditer` 全匹配），不再「某文件没写就跳过」；配图/例题分项回源现算（小初 `MEDIA_SVGS` 键与 `POINTS[].ex`、高中 `<figure>` 与 `<strong>例 N>`）；信息图 PNG 与 `gen.py` 由 `assets/gen.manifest.json` 哈希绑定；禁「原创配图 690」失实措辞；体积表对照 dist 实际 KB（容差 0.3）。改文案数字忘了同步数据、或体积表过时，这里直接报错退出 1。

## 发布

发布统一走脚本（加固 1 / 审查 H1），任一步失败即停：

```bash
python build/release.py             # 构建 → 全部门禁 → 校验干净且 HEAD 已推 origin/main → 推 gh-pages → verify_live --only gh
python build/release.py --dry-run   # 只跑本地构建与全部门禁，不碰远端
python build/release.py --no-wait   # 线上核验只查一次，不等待 Pages 部署
```

脚本会拒绝：工作区不干净、不在 `main`、构建后 `dist/` 或 `DEVELOPING.md` 出现未提交变化、任一 `--check` 失败、HEAD 未推送到 `origin/main`、`gh-pages` 出现六页 `.nojekyll` 之外的文件、线上 md5 不一致。

**三端同步**：`main` + `gh-pages` + `workbuddy.host` 必须对齐。备用线路用 `workbuddy_sites_deploy` 重发 `dist/`（`entryHtml=index.html`、`language=static`，沿用 appId `wbapp_Js08pT7Mi1Rqz29VGF5gq8` 与分享码 `K5PTXXUQ3N`），随后 `python build/verify_live.py --no-wait` 核验双端六页 md5 与本地逐字节一致。发布同意不跨轮次，只有用户当轮明确要求同步/发布时才覆盖线上链接。

手动推送只作兜底（脚本不可用时；若远端 `gh-pages` 已有他人提交，改为基于 `origin/gh-pages` 增量提交，勿 force 覆盖）：

`gh-pages` 用独立目录推送，不经 `main` 分支，也不碰工作区：

```bash
# 1) 源码与产物
git push origin main

# 2) 静态产物（先 cp 到独立目录再推，确保只含六份 html）
rm -rf .tmp/pages && mkdir -p .tmp/pages && cd .tmp/pages
git init -b gh-pages && git remote add origin git@github.com:TTbingo/k12-math-atlas.git
cp ../../dist/{index,primary,junior,senior,history,showcase}.html . && : > .nojekyll
git add -A && git commit -m "发布" && git push -f origin gh-pages
```

`.nojekyll` 必须带。Pages 构建约 25 秒，验证用 `curl -o /dev/null -w "%{http_code} %{size_download}"`，体积应与本地 `dist/` 完全一致。

README 信息图重新生成：`python assets/gen.py`（Chrome headless 截图 2x）。共 5 张：`hero` / `structure` / `structure-mobile`（手机简化版，README 折叠块引用）/ `capabilities` / `numbers`。生成成功后写 `assets/gen.manifest.json`（`gen.py` 与 5 张 PNG 的 sha256），`check_copy.py` 据此校验「改了脚本没重生成 / PNG 被单独替换」。

## 对宿主站的改动（2 处注入点，业务逻辑零改动）

1. `</head>` 之前：`<script id="k12-theme">` 预置 `data-theme`（防暗色用户白闪）+ `<style id="k12-ui">`。
2. `</body>` 之前：`<script id="k12-data">window.K12=…` + `<script id="k12-runtime">`。

详情页增强全部由运行时完成：猴补丁 `window.openDetail` + `MutationObserver` 兜底，不碰宿主的模板字符串与 `applyHashRoute`。

`window.K12` 除 `{levels, threads, items, bridges, links, stage}` 外，还带：

- `mif`：`{当前学段: {篇目 id: {u: 链接, t: 英文标题}}}`，每站只装自己学段那一份
- `res`：资源附录 4 张卡（仅小初两站打包；高中没有分年级外部题库，不挂按钮）

## 锚点协议

```
#open=<id>&from=<stage>:<id>
```

- `open`：目标篇目 id（兼容带前缀写法 `p:xxx`，运行时自动剥前缀）
- `from`：来源篇目，决定「← 返回 XX · 篇名」胶囊的去向
- 快照抽屉的「打开完整精讲」按钮即按此格式生成链接，三份文件同目录即可直达

`file://` / `blob:` 场景下跨文件导航会给出明确提示，而不是死链。

## 数据层

6 级纵贯坐标（`levels`）：小学 1–3 / 小学 4–6 / 初中 7 年级 / 初中 8–9 年级 / 高中必修 / 高中选必。

7 条纵贯轴（`threads`），216 篇全部有归属：

| 轴 | L1 | L2 | L3 | L4 | L5 | L6 | 合计 |
|---|---|---|---|---|---|---|---|
| 数的扩充轴 | 14 | 9 | 8 | 0 | 1 | 0 | 32 |
| 代数与方程轴 | 12 | 8 | 14 | 7 | 2 | 0 | 43 |
| 函数与变化轴 | 0 | 3 | 2 | 8 | 9 | 2 | 24 |
| 平面与解析几何轴 | 7 | 7 | 5 | 27 | 3 | 6 | 55 |
| 空间立体几何轴 | 2 | 4 | 1 | 1 | 2 | 2 | 12 |
| 统计与概率轴 | 2 | 4 | 2 | 7 | 2 | 4 | 21 |
| 逻辑、计数与建模轴 | 5 | 18 | 1 | 0 | 2 | 3 | 29 |
| 合计 | 42 | 53 | 33 | 50 | 21 | 17 | 216 |

桥接 196 条：小学→初中 92、初中→高中 94、小学→高中 10。平均每篇 1.81 条直接关联。

每条桥是 `[from, to, why, rel]` 四元组。`rel` 决定它在坐标卡里的位置：`prereq`（前置/合理衔接，页面「向下溯源」只读这一类，138 条）、`bridge`（工具/技能/方法衔接，29 条）、`extend`（主题延伸，20 条）、`analogy`（类比/推广/特例，9 条）。后三类只在来源篇目的「向上延伸」里出现，不冒充前置；`build.py` 与 `export_graph.py` 校验枚举。

轴分布的不对称是知识点本身的结构，不是漏挂：平面与解析几何轴 L4 有 27 篇（初中全等/相似/圆/锐角三角比集中期），L6 仅 6 篇；数的扩充轴 L4、L6 为空（实数运算与复数几何意义各归 L5）。

### 术语学段分义：稀疏覆写，不是每词三份

`quickref.json` 的术语只有三类可选字段，加字段前先看这里：

| 字段 | 含义 | 约定 |
|---|---|---|
| `defn` / `use` | 全貌定义 + 一句白话 | **必填，205/205**。它同时是任何学段的兜底说法，必须脱离上下文也能独立看懂 |
| `defn_by` | `{p|j|s}` 分学段覆写 | **可缺档**。小学口径与后续严格定义不同就写（现 27 条：概念跃迁 14 + 小学口径单列 13），没写的学段回落到 `defn` |
| `tag` | 单行徽章（≤40 字） | 只给超纲词（现 5 条）标注「正式学习在哪」，避免被当成必考 |

为什么不做成 205 词 × 3 档全量：绝大多数术语（勾股定理、判别式）在小学到高中说的是同一件事，硬编三份只会制造不一致和维护成本。判断标准是「同一句话能不能同时给小学和高中生看」——不能才拆。

已拆的 27 条分两类：**概念跃迁 14 条**——正弦、余弦、正切、切线、抛物线、方差、数列、等差、等比、对称性、单调性、频率、极值、拐点（其中「拐点」是唯一三档齐全的：小学路线拐点 / 初中折线转折 / 高中二阶导数变号，因为它同时挂在小学「方向与位置」和高中导数篇上）；**小学口径单列 13 条**——长方体、正方体、圆柱、圆锥、扇形、旋转、折线图、体积、循环小数、无限不循环、抽屉原理、韦恩图、方阵（小学看的是 6 个面 12 条棱、弧加两条半径、线段把数据点连起来，而不是直四棱柱、旋转体、弧长公式、平面直角坐标系、有理数、矩阵）。

## 数字口径

对外展示与文案里出现的每个数字都按这张表，可逐项复核：

| 维度 | 数量 | 构成与口径 |
|---|---|---|
| 核心知识点 | **216** | 小学 95 / 初中 83 / 高中 38 章（导读与附录不计入分母） |
| 纵贯主线 | **7** | 铺在 6 级坐标（L1–L6）上 |
| 跨学段桥 | **196** | 小学→初中 92 / 初中→高中 94 / 小学→高中 10 |
| 互动实验台 | **90** | 小学 30（站内称「教具」）/ 初中 30 / 高中 30，各站 `LAB_META` 或 `SENIOR_LABS` 逐条计数 |
| 含实验台引用 | **195** 篇/章 | `k12.json` `lab=1`：小学 74（源页 `POINTS[].lab` 非空）+ 初中 83 + 高中 38（实验台 `chapters` 全覆盖）；是「挂了实验台引用」的布尔标记，不是「有几套」 |
| 分级例题 | **1583** | 小学 695 / 初中 262 / 高中 626 |
| 内嵌配图 | **696** | 小学 120 / 初中 84（本站自绘）+ 高中 492（原作者素材）；勿称「原创 696」 |
| 外部图解与测验 | **145** | Math is Fun，小学 68 / 初中 77（高中无挂载） |
| 术语速查 | **205** 条 | 1116 条有效关联覆盖 194 篇，38 条附英文名与首次定义章节；来源为高中词表 149 + 小初表 59，3 条重名合并。**学段按证据重标后**（`refine_stages()`，证据＝附录 B／篇目标题命中／`defn_by` 学段键）：小学可查 67 / 初中 82 / 高中 119 |
| 公式速查 | **435** 行 | 高中附录 A 表体 391 行 + 小学 23 + 初中 21；高中行内 `math-inl` 另有 1017 个 |
| 权威资源入口 | **4** | 智慧教育平台 / 可汗 / GeoGebra / Math is Fun |

口径说明：

- **例题**：小初取 `POINTS[].ex` 数组条数；高中取正文 `<strong>例 N</strong>` 标记数（仅 38 章正文，导读与附录不计）。
- **配图**：小初取 `POINTS[].md` 槽位数（即每篇实际渲染出的图，本站自绘）；高中取正文 `<figure>` 数，与 `META.chapters[].svgs` 合计一致（492），属「踏雪寻牛 · 多练网」原作者素材。696 是**内嵌配图**总数，不是原创总数——版权声明见 README 末节。
- **初中 84 而非站内标题的 87**：`MEDIA_SVGS` 共有 87 张，其中 `map-algebra` / `map-geometry` / `map-statistics` 三张是知识地图，未挂到任何篇目，故实际挂载 84 张。
- **高中 38 章而非站内标题的 50 篇**：高中站含 38 章正文 + 7 篇导读 + 3 篇附录 + 2 篇说明，共 50 个页面；中枢与展示页统一用「38 章」表示核心知识点。
- **跨学段覆盖**：向下溯源（只计 `rel=prereq`）70 篇（初中 39 / 高中 31）、向上延伸（任一出边）178 篇（小学 95 / 初中 83）、本轴最高落点 182/216 篇；两栏皆无 7 篇（小学 0 / 初中 0 / 高中 7）。任何「每篇都有」的表述都不成立，写文案前先跑一遍统计。

## 体积

<!-- AUTO:sizes:begin · 由 build/gen_sizes.py 生成，块内手改无效 -->
| 文件 | 纯净基线 | 产物 | 增量 |
|---|---|---|---|
| primary.html | 2533.4 KB | 3309.6 KB | +776.2 KB |
| junior.html | 2041.2 KB | 2819.4 KB | +778.2 KB |
| senior.html | 3210.1 KB | 3975.0 KB | +765.0 KB |
| index.html | — | 891.5 KB | — |
| history.html | — | 449.6 KB | — |

增量全部是内嵌数据（216 篇快照 + 196 桥 + 7 轴 + 本学段外部图解 + 速查抽屉的 435 行公式 / 205 条术语）与运行时，无外部请求：单文件拷到手机，抽屉内容仍然完整可读。速查数据 `quickref.json` 226.6 KB，四份产物各内嵌一份。

中枢 `index.html` 与 `history.html` 由模板与数据现拼，没有独立的壳基线，故基线列留空。

内嵌块体积（R13 上限；超限即停，重新评估 R18「在线版外置 / 离线版内联」）：

| 内嵌块 | 出现位置 | 实测 | 上限 |
|---|---|---|---|
| 3D 内核 base64（`k12-three-b64`） | 三站各 1 份 | 186.1 KB | 200 KB |
| 3D 内核运行时代码（`k12-3d`） | 三站各 1 份 | 50.1 KB | 60 KB |
| 速查数据（`qr` / `QR`） | 四份各 1 份 | 252.8 KB | 270 KB |
| 三站 K12 数据块（`k12-data`） | 三站，最大 junior.html | 432.6 KB | 460 KB |
| 中枢内联脚本（`index.html`） | 中枢 1 份 | 845.7 KB | 890 KB |

中枢内联脚本含 K12 165.9 / CORPUS 169.1 / AUX 21.8 / RES 2.0 / QR 252.8 KB 与 app 逻辑；三站 `k12-data` 含本学段 K12 快照、图解与 252.8 KB 的 `qr`（同一份速查数据四端各嵌一次）。

整页体积上限（审查 M4；含 src 正文、CSS、运行时与全部内嵌块）：

| 页面 | 实测 | 上限 |
|---|---|---|
| primary.html | 3309.6 KB | 3500 KB |
| junior.html | 2819.4 KB | 2950 KB |
| senior.html | 3975.0 KB | 4200 KB |
| index.html | 891.5 KB | 930 KB |
| history.html | 449.6 KB | 520 KB |
| showcase.html | 34.6 KB | 38 KB |
<!-- AUTO:sizes:end -->

## 对外事实登记（复述点清单）

同一个事实会被复述到很多地方。2026-12-14 复盘统计：216 篇这个数字在 7 个文件里各有一份，
其中 3 个（`hub_shell.html`、`hub_app.js`、`k12_runtime.js`）不在任何校验范围内，
加第 216 篇时全部漏改，线上首页连「0 / 94」都还在。

所以每个对外数字都必须在这里登记「真相源 / 复述点 / 怎么守」。**新增数字先登记，再写文案。**

| 事实 | 真相源 | 复述点 | 守门方式 |
|---|---|---|---|
| 篇数 216（95/83/38） | `k12.json` → `items` 按 `st` 计数 | README、showcase、`assets/gen.py`、`hub_shell.html`、`hub_app.js`、`k12_runtime.js`、`resources.json` | 模板写 `__N_ALL__`/`__N_P__`/`__N_J__`/`__N_S__` 由 `build.py` 注入；`check_copy.py` 禁模板里出现 215/216/94 字面量 |
| 跨学段桥 196（92/94/10，rel 四类） | `k12.json` → `bridges` 四元组 `[from,to,why,rel]` | 同上 | `__N_BRIDGE__` + check_copy 三项 |
| 例题 1583（695/262/626） | 小初 `POINTS[].ex`、高中 `<strong>例 N</strong>` | README、`assets/gen.py` | check_copy 对账 |
| 内嵌配图 696（120/84/492） | 小初 `MEDIA_SVGS` 键与 `POINTS[].md` 引用、高中 `<figure>` | README、`assets/gen.py`、showcase 墙 | check_copy 回源现算，并查「无缺图 / 无孤儿配图」 |
| 公式 435 / 术语 205 | `quickref.json` | README、`assets/gen.py`、抽屉页脚 | check_copy + `check_quickref()` 结构断言 |
| 术语定义 205 / 205 | `glossary_pj.json` 的 `plain` + `glossary_extra.json` 的 `defn` | 抽屉「是什么 / 怎么用」、搜索命中 | `gen_quickref.py` 缺一条即非零退出；`check_quickref()` 断言 defn ≥20 字、`cat` 只取五类 |
| 学段分义 27 / 拓展标签 5 | `glossary_extra.json` 的 `defn_by` / `tag` | 抽屉「是什么（本学段）」+ 折叠演化、徽章 | `gen_quickref.py` 键只准 p/j/s、每档 ≥20 字、无兜底 defn 即中止；`check_quickref()` 复核同一组约束；`check_copy.py`「术语分学段」守门（含 p 档的词必须有 p 档、小学可见定义禁越级词） |
| 关联核心篇目 `core`（按词算，不写死总数） | `quickref.json` 的 `terms[].core`，由 `rank_term_articles()` 现算 | 抽屉首屏卡片、「核心相关 N 篇」与「展开其余 N 篇」 | `gen_quickref.py` 首屏占比 >45% 即中止；`check_quickref()` 断言 core 是整数、≤ 关联数、关联无重复、占比 ≤45% |
| 实验台 90（30/30/30） | 小初 `LAB_META`、高中 `SENIOR_LABS` | README、`assets/gen.py`、`hub_shell.html` 胶囊 | check_copy「中枢实验台胶囊」 |
| 含实验台引用 195（74/83/38） | `k12.json` `lab`（源页 `POINTS[].lab` 非空 / 高中 `chapters` 覆盖） | 抽屉与结果卡「含实验台」标签 | `build.py` `check_lab_maps()` 逐篇回源比对 + `LAB_META` 无悬空无孤儿；与「90 套」不同口径 |
| 注入块体积上限 | 四份 dist 实测（`gen_sizes.chunks()`） | DEVELOPING 体积块的新表 | `gen_sizes.py` 生成；超限退出 1（触发即评估 R18 双产物） |
| 四份体积 | `src/*.html` 与 `dist/*.html` 实际字节 | `DEVELOPING.md` 体积块 | `build/gen_sizes.py` 生成，块内手改无效 |

三条硬规则：

1. **渲染模板不写字面量**。`patch/*.html`、`patch/*.js`、`build/data/resources.json` 里出现的对外数字一律用 `__N_*__`，`build.py` 构建时替换；占位符拼错会让构建直接中止。
2. **全称量词先跑覆盖率**。「每篇 / 所有 / 全部 / 都」这类断言写下之前，先用数据跑一遍统计——历史上「每篇都有向下溯源」实际只有 78 篇，「690 张原创配图」实际有 492 张是他人的。
3. **「命中条」不是「命中篇」**。搜索按语料分块计数，一篇可能命中多块；对外说篇数还是条数必须先看界面实际显示。

## 校验与守门

```bash
python build/build.py              # 构建；顺手重写 DEVELOPING 的体积块
python build/build.py --check      # 结构 + 69 项对账 + 体积块/内嵌块/整页上限 + 底稿回源 + 内存重建新鲜度
python build/gen_quickref.py --check  # 速查数据与公式 id 映射是否与词表同步（幂等）
python build/export_graph.py --check  # 跨仓契约与例题是否最新、ID 有无删除、字段类型快照是否一致
python build/release.py --dry-run  # 发布前本地全门禁（等同上面几条 + patch/*.js 语法）
python build/verify_live.py        # 发布后：双端六页 md5 比对
```

`contract/` 是给外部消费方（如 `k12-math-tutor`）的只读契约，由
`build/export_graph.py` 从 `build/data` 导出，**不要手改**：

- 导出必须字节可复现（键排序、无时间戳、`newline=''`），否则 `graph_version` 失去意义；
- `ids.lock.json` 冻结节点 id / 术语词 / 公式键，`--check` 发现已冻结 ID 消失就退出 1
  （删 id 会把别人已发布的深链和映射表打断，改名要留 alias）；
- 锁键是**一一对应表**不是计数摘要：公式锁键 = 源数据显式 id（高中 `hs-f-NNN` 由
  `gen_quickref.py` 的 `build/data/formula_ids.json` 维护，小初 `pj-NNN` 来自词表），
  不再按同节重名顺序加 `#2`/`#3`（审查 M3：插入/删除同名公式、改条件错别字都不换键；
  公式重排按内容签名复用旧 id，改字按同章同节配对保留 id，新增才取下一个序号）；
  导出时断言 216 节点 / 205 术语 / 435 公式键唯一且条数相等，不满足直接退出 1；
  `diff_lock` 用 `Counter` 比多重集（不是 set），删掉旧锁重复组里任意一条也会报 gone；
  桥不在锁里，`export_graph.py --check` 会以已提交契约为基线条目列出桥的新增/删除/改判清单；
- 契约只导出结构、术语与公式，不含章节正文与配图；但术语释义、公式条目与结构
  同样源于第三方附录 A/B，**一律只限非商业引用**（`notice` 字段写死了这句）。
- **字段类型快照（审查 A1）**：`contract/field-types.json` 记录契约各组字段的 `types` / `optional`；删字段、改类型、改可选性属破坏性变更，`SCHEMA` 未 +1 时 `export_graph.py` 拒绝写出、`--check` 判红；新增可选字段无需升版，重跑导出更新快照即可。
- **契约版本语义（R12）**：`schema` 是整数主版本（当前 1），删字段 / 改语义 / 改列序等破坏性变更才 +1，新增可选字段不增；`graph_version` 是内容哈希、不表达兼容性，兼容性只看 `schema`。`contract/README.md` 必须写全契约 JSON 实际出现的每个字段——`check_copy.py` 逐键核对（少写一个即判红）、`schema` 主版本写错或三份文件不一致也判红；`export_graph.py --check` 时锁文件的 `schema`/`graph_version` 与当前不符同样拒绝。
- **例题单独一份**（`atlas-examples.json`，957 道小初）：396.0 KB，是主契约（426.0 KB）的 93%，
  合进去会让每个只要结构的调用都背这个体积；它有自己的 `examples_version`，
  例题增删不改 `graph_version`。**高中例题不导出**——它们在第三方正文里，
  只能链过去，`--check` 会同时比对这份文件。

改过 `glossary_pj.json` / `glossary_extra.json` 就必须重跑 `gen_quickref.py`，
否则 `quickref.json` 还是旧的；CI 的 `--check` 会拦住，不必靠记性。契约同理：
改过 `build/data` 就要重跑 `export_graph.py`。

三个已经付过代价的坑，不要再踩：

- **`--check` 不写产物**。改完源码直接跑 `--check` 再去看 `dist/`，看的是上一版。必须先跑无参 `build.py`。
- **Pages 的 `max-age=600` + 同位替换**。215→216、94→95、186→187 都是同位数字，产物字节数一模一样，靠体积判断新旧必然误判。只认 md5，`verify_live.py` 会带 `?v=<时间戳>` 绕缓存。
- **workbuddy.host 的子页有门禁**。直访 `/primary.html` 返回 403，要先开 `?sharecode=` 首页种 `__wb_rsc` cookie；`verify_live.py` 已内置这一步，三站「复制本节链接」发给新访客时也要考虑这个限制。

## 其他实现约定

- **高中正文以 gzip/Base64 打包**（`BODIES_GZ_B64`）；抽取脚本用 `zlib.decompress(raw, 16 + zlib.MAX_WBITS)` 解压，只读不改原文。
- **语料做了清洗**：`[[别名]]` 与图槽位 id（`circletan` 之类英文串）会从检索片段中剔除，避免搜出无意义字符串。
- **基线来源**：`src/` 由 `strip_v4.py` 从成品包还原，只删「自带融合层」（`k12-fusion-css` / `k12-fusion-js`）与 `MIF_LINKS`，知识内容（含初中新增 12 个实验台、小学人教版册次归并）原样保留。
- **掌握度**：存 `localStorage`，按学段分键，纯本地。
- **速查术语的学段不按来源一刀切**：`terms.json` 是全站检索词表，`a` 字段是全文本匹配的产物，噪声很大（「复数」曾被挂到「1~20 的认识」）。所以 `refine_stages()` 只用两类证据：①词在附录 B 术语表里 → 高中；②词出现在某篇**标题**里 → 该学段；正文子串命中一律不采信。反过来，一篇高中篇目都不沾的词直接改判小初，不再保留 `['s']`。`build.py` 的 `check_quickref()` 把这条固化成硬断言：标高中必须有高中篇目。
- **速查条数不再写死在构建脚本里**：原先 `len(terms) != 205` 会让每次加词都炸构建。现改为结构断言（空词条、重名、学段非法、高中无篇目），条数只做下限防呆。
- **分义档的键名是封闭集合**：`defn_by` 只认 `p/j/s`，多一个 `k`（初中？）或写 `junior` 都会在 `gen_quickref.py` 中止，因为前端是 `t.defn_by[STAGE]` 直接取键，写错的档会静默不生效。断言放在生成期而非渲染期，就是为了让错在构建时炸，而不是等用户点开看见旧说法。
- **授权分两层**：`LICENSE` 保持标准 MIT 首行（GitHub 才能识别徽章），第三方素材的边界写在 `NOTICE`，避免因拼接声明把整个协议拖成 NOASSERTION。
- **课堂三件套挂在坐标卡头部**：`⛶ 全屏 / 🔗 链接 / 🖨 打印` 三个按钮放在 `.k12-band-head` 里，卡片重建就跟着重建，不用单独管生命周期。全屏走 `body.k12-proj` + `requestFullscreen` 双保险：即便浏览器拒绝全屏，也还能进入「投影态」（收起导航与页头、正文放大）；Esc 一定退得出来。
- **复制链接用 `file://` 也能用的兜底**：优先 `navigator.clipboard`，非安全上下文退回 `textarea + execCommand`，失败就把链接直接显给用户，不做静默失败。分享链接的基址固定为 GitHub Pages（`SHARE_BASE`），不用 `location.href`：`workbuddy.host` 子页有 sharecode cookie 门禁，用当前地址拼出的链接发给别人会 403，`file://` 下更会复制出本地路径。
- **同义词只有一份**：`patch/shared_qr.js` 注入四端（中枢 `__SHARED__`，三站 `k12-qr-shared`），新增词条改这一处即可。原先中枢独有、三站缺失，属于两套抽屉的功能漂移。
- **册次不重写数据，只在渲染层归一**：小学 `v` 有 30 种写法（`四上` 与 `二下 / 四上` 混排），中枢用正则统一解析成 `{年级, 上/下}` 再筛，`k12.json` 一个字节不动，三站原有册次显示不受影响。
- **中枢 7×6 主线默认折叠**：首页「7 条纵贯主线 · 6 级坐标」收在 `details#thread-fold` 里，点标题展开；带 `#axis=<轴>` 的链接进来时 `readHash()` 自动 `open`，否则直达链接会落在收起的内容上。只动模板与展示，不改数据。
- **最高落点降为次级入口**：`.k12-peak` 由青绿底主按钮改为虚线描边 + 正文色，排在「向下溯源 / 向上延伸」之后；展示页坐标措辞只说「排在第几级、前后各几级」，不判断超前/落后——L1–L6 是学段坐标，不是学生进度。
- **检索语料是底稿 + 派生（R13）**：`build/data/corpus.json` 是原始底稿，产物内嵌语料是 `build_corpus()` 在底稿上并入各篇 `kw` 与 `terms.json` 词条的派生结果（幂等、确定性）；`--check` 与构建走同一个函数重建，再与 `dist/index.html` 内嵌的 `CORPUS` 逐字比对，不再把静态 `corpus.json` 当成产物语料。
- **`lab=1` 是引用标记不是套数（R13）**：`k12.json` 的 `lab` 由源页布尔化而来（小初 `POINTS[].lab` 非空且 ∈ `LAB_META`，高中实验台 `chapters` 覆盖该章），`check_lab_maps()` 逐篇回源比对并查 `LAB_META` 无孤儿；全站 90 套实验台与 195 篇/章「含实验台」是两个口径。三站重复携带的内嵌块（3D b64 / min / quickref / k12-data / 中枢脚本）体积在 `gen_sizes.py` 实测并设上限，超限退 1，触发即评估 R18 双产物。
- **内联 JSON 转义与同义词查表（R11）**：`build.py` 的 `dump()` 把 `<` 写成 `\u003c`，数据里万一出现 `</script>` 或 `<!--` 不会提前闭合脚本（JS / `JSON.parse` 解码后与原字符等价）。`shared_qr.js` 的 `MAP` 改为 `Object.create(null)` 无原型对象，`pick()` 与中枢 `synonymOf()` 都走 `hasOwnProperty`，搜 `constructor` / `toString` 不再命中原型链抛错。中枢搜索在进页时预计算 `SIDX`（标题/概念/关键词小写各一份），输入时不再对全库重算；长句兜底拆词先去重、最多取 8 个词。
- **术语分学段审计（R14）**：小学档查到的释义一律小学口径——`st` 含 `p` 的词只要带 `defn_by` 就必须有 `p` 档（否则直接看初/高中定义），`check_copy.py` 逐词判红；小学可见定义（`defn_by.p` 或回落的 `defn`）不得出现 `圆周角 / 刚体 / 非负度量 / 直四棱柱 / 旋转体 / 平面直角坐标系 / 矩阵 / ⌈ / 有理数 / 无理数 / 全等 / 集合 / 有限可加` 这些初高中专有词；`use` 不得回退到审计前的冲突说法（长方体「六个面都是长方形」、极值「不一定是全局最高或最低」、无限不循环「也就是无理数」）。审计同时修了两条事实错误：扇形图定义把「周角（360°）」误写成「圆周角」，角的分类把钝角写成 `90°~180°`（含端点）。
- **CI 只做门禁不改发布**：`.github/workflows/check.yml` 跑构建 + 两次校验，gh-pages 由本地 `release.py` 脚本推（它先跑完全部门禁再推），避免自动化与手工发布抢同一个分支。
- **搜索同义词与原词并搜（审查 H2）**：`hub_app.js` 的 `runSearch()` 把原词与同义词一起搜，取更高命中级别（标题 > 概念 > 关键词），摘要高亮用实际命中的那个词；同义词只增加召回、不替换原词——此前只搜同义词，「斜率」会丢掉只写斜率的高中导数/直线方程等篇目。三站速查抽屉本来就是「原词 OR 同义词」，不受影响。
- **搜索截断与输入法组合态（审查 M2）**：命中超过 30 条先显示前 30 条并给「显示全部 N 条」，展开后不过滤；搜索框（中枢主搜索、中枢速查、三站速查）监听 `compositionstart` / `compositionend`，拼音未上屏时不触发搜索。
- **公式显式 id（审查 M3）**：高中附录 A 的 391 条公式由 `build/data/formula_ids.json` 分配 `hs-f-NNN`（小初沿用 `pj-NNN`），契约 formula 对象带可选 `id`；锁键直接用显式 id，插入/删除同名公式或改条件错别字都不换键（重排按内容签名复用、改字按同章同节配对保留、新增才取新序号）。
- **UI/UX 复审修复（v3：移动端、搜索与发现）**：
  - 三处断链：中枢全局点击监听跳过 `e.target.isConnected=false` 并放行 `.search / .k12-drawer / .k12-mask`，点「显示全部」或关抽屉不再把结果关掉；搜索框 `focus` 有词时恢复上一次结果（`srState` 命中仍在时直接重渲染）；中枢快照 / 速查 / 按课本找跳转统一带 `&from=hub`，三站 `renderBack` 识别后显示「← 返回总览」胶囊直达 `index.html`；小学/初中 `readHash` 在 `openDetail` 改写 hash 前先 `history.replaceState('#point/<id>')`，避免多压一条历史记录导致返回两次（复验通过：一次后退即回中枢）。
  - 移动端：中枢备份/恢复移进页脚、顶栏只留品牌 + 「∑ 公式与术语」+ 主题；`≤640px` 隐藏 hero 标签/长简介/三个非掌握度统计，搜索框 16px 防 iOS 焦点放大，`.sr` 取消 `max-height`，年级按钮 5 列网格；关闭键 44×44、`.ghost` / `.gf-b` / `.sr-more` 均 ≥44px；三站 `.k12-nav` 在 `≤760px` 改为底部固定条并隐藏品牌，坐标卡在 `≤640px` 隐藏六格、说明与全屏按钮。
  - 宿主顶栏收口：三站既有顶栏在窄屏横向溢出（小学 430 / 初中 454 / 高中 556px），会把移动端布局视口撑宽，`fixed; bottom:0` / `width:100%` 会落到可视区外。`k12_ui.css` 的 `≤640px` 覆盖宿主顶栏：小初隐藏站名只留角标、高中隐藏站名与进度胶囊、`.search-wrap` 允许收缩（`min-width:0`）、顶栏图标按钮 44×44、搜索框 16px，`≤380px` 再收间距与模式按钮。实测三站首页/详情页 + 中枢在 320–768px 十六档宽度下 `scrollWidth === clientWidth`；底栏、返回胶囊、提示条、抽屉恢复常规 `fixed; bottom:0` / `width:100%` 锚定（不再用 `100vw / 100vh` 硬算偏移）。
  - 深色对比：`[data-theme="dark"]` 下橙底白字（2.85:1）统一改深色字 `#1C1917`（6.15:1），覆盖中枢的品牌块 / 年级 / 主线 / 速查 tab / 抽屉主按钮与三站的导航当前项 / 坐标卡当前格 / 速查 tab。
  - 关系与空态：中枢快照的「向上延伸」与三站坐标卡出边加 `k12-rel` 小标签（前置 / 衔接 / 延伸 / 类比），无关联时给说明；按课本找点章节先开快照，正文入口留在抽屉底部。
- **移动端兼容性（审查 M6，待真机验证）**：目前没有 iOS Safari / 低端 Android WebView 的真机记录。代码侧已有防护：`k12_3d.js` 检测 WebGL2、不可用则 `degrade()` 并监听 `webglcontextlost`；`localStorage` 读写与全屏均有 try/catch 降级；3D 离线内核点击才解压。上线前建议在真机各过一遍：首屏加载耗时与内存、搜索输入法组合态、3D 打开与退出、暗色模式、打印、全屏、断网离线打开；有失败用例再补降级。

## 数学内容变更

完整构建及 `--check` 会校验[逐项审定记录](quality/README.md)。修改例题、解答、图注或 SVG 后，须先独立复算、只更新对应条目的 `ref`/`sha256`/`status`/`evidence`，不得批量沿用旧指纹或整表置「通过」；关联例题内嵌配图变化时同步该例题指纹。`python build/math_quality.py --strict` 要求 2279 条全部「通过」（2026-12-28 `aff04c8` 起为全绿）。
