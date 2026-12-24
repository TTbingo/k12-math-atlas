# contract/ — 跨仓知识契约

给 **k12-math-tutor** 之类的消费方用的只读知识底座。生成物由脚本产出，**不要手改**：

```bash
python build/export_graph.py           # 写 atlas-graph.json + atlas-examples.json + ids.lock.json
python build/export_graph.py --check   # CI：产物是否最新、有无删除已冻结 ID
```

| 文件 | 用途 |
|---|---|
| `atlas-graph.json` | 自描述契约：216 节点 + 185 桥 + 205 术语 + 435 公式 + 7 轴 + 6 级 |
| `atlas-examples.json` | 957 道小初例题（695 / 262），列序 `scene/context/question/answer/solution`；**高中例题未收录** |
| `field-types.json` | 仓库侧字段类型快照（`schema` + 各组字段的 `types` / `optional`）：导出与 `--check` 据此拦截未升 `schema` 的破坏性变更；消费方可忽略 |
| `ids.lock.json` | 冻结清单：节点 id / 术语词 / 公式 id，**只增不删**；公式锁键用源数据显式 id（高中 `hs-f-NNN`、小初 `pj-NNN`，与顺序无关，插入/删除同名公式不会让其他键漂移）；导出时断言 216/205/435 条一一对应 |

例题为什么单独一个文件：383.0 KB，是主契约（423.7 KB）的 90%。合成一个文件，任何只要结构的调用都得背这个体积；分开后消费方按需取，且例题换了不影响 `graph_version`（它有独立的 `examples_version`）。

**例题的授权与结构契约不同**，这条最容易被想当然：小学/初中例题由作者原创、随仓库 MIT，可以整段给；高中例题在第三方正文里，未收录、不得转载或改写，只能链过去。契约不给高中例题，不是遗漏。

## 四条规则

1. **确定性**：键排序、无时间戳、`newline=''` 写入。同一份 `build/data` 必须得到同样的字节，否则每次导出都产生 diff，`graph_version` pin 就没意义。
2. **`schema` 是整数主版本**：`atlas-graph.json`、`atlas-examples.json`、`ids.lock.json` 三份文件顶层都带 `schema`（当前 `1`）。只有**破坏性变更**才 +1——删字段、改字段名、改字段类型或语义、调整例题列序；**新增可选字段不递增**。字段形状由 `field-types.json` 快照把守：删字段 / 改类型 / 改可选性时若 `SCHEMA` 未 +1，导出脚本直接拒绝写出、`--check` 也判红。消费方读到不认识的 `schema` **必须拒绝解析并报错**（如 `if (doc.schema !== 1) throw`），不要按旧结构硬读。
3. **`graph_version` 是内容哈希，不表达兼容性**：全部内容的 SHA-256 前 16 位（不含版本字段本身）。任何一处字节变化都会换值；**不要拿它比较大小、排新旧或判断兼容**——结构兼容性只看 `schema`。它的用途是让消费方把「我用的是哪一版图谱」写进快照元信息、做精确匹配。`atlas-examples.json` 另有自己的 `examples_version`（同一算法、不含自身），所以例题增删不改主契约的 `graph_version`。
4. **ID 只增不删**：删 id 等于打断别人已发布的深链与映射表。`--check` 发现已冻结 ID 消失时退出 1；新增 ID 必须跑一次不带 `--check` 的导出并提交锁文件。

## 字段

**顶层**（`atlas-graph.json`）：`schema`、`graph_version`、`counts`（现算条数：`nodes` / `bridges` / `terms` / `formulas` / `threads` / `levels` / `examples`）、`levels`、`threads`、`nodes`、`bridges`、`terms`、`formulas`、`anchor`（`article` 深链模板 / `stagePage` / `hub` / `note`）、`notice`（授权边界，见消费方义务）。

**node**（一篇知识点）

| 字段 | 说明 |
|---|---|
| `id` | 站内锚点用的稳定 id，如 `m2-02-05-pythagoras`；`#open=<id>` 就是它 |
| `ref` | 带学段前缀的键，如 `j:m2-02-05-pythagoras`；桥与关联都用它 |
| `stage` / `grade` | `p`/`j`/`s`；`一上`、`八下` 这类教材册次 |
| `title` / `short` / `essence` | 标题 / 短标题 / 一句话本质（`essence` 适合直接进提示词） |
| `axis` / `level` | 7 条纵贯轴之一；6 级坐标 0–5 |
| `hasLab` | 该篇/章是否挂了交互实验台引用（`k12.json` 的 `lab=1` 布尔化：小初看源页 `POINTS[].lab` 指针非空，高中看实验台 `chapters` 是否覆盖该章）；是引用标记，不是实验套数 |

**bridge**：`from` / `to`（两端节点的 `ref`）、`why`（这条跨学段衔接的一句解释——**这就是「知识脉络」的现成素材**）、`rel`（关系类型）：`prereq` = 前置/合理衔接（只有这类可当「前置/溯源」用）、`bridge` = 工具/技能/方法衔接、`extend` = 主题延伸、`analogy` = 类比/推广/特例；后三类是弱关联，不要当必备前置。

**term**：必有 `w` 词、`stages` 可查学段、`domain` 领域（数与运算/图形与几何…）、`category` 性质（核心概念/定理与不等式…）、`defn` 全貌定义、`use` 一句白话、`nodes` 关联篇目、`core` 核心篇目数；可选 `en` 英文名、`defnBy` 学段分义（可缺档，缺档回落 `defn`）、`tag` 超纲提示、`firstChapter` 首次定义章（`{key, section}`）——可选字段**有才出现**，读之前先判断键在不在。

**formula**：必有 `formulaHtml`（含 `.math-inl` 标记的富文本，文字输出要自行转 Unicode 上下标）、`condition`、`stages`；可选 `id`（显式稳定 id：高中 `hs-f-NNN`、小初 `pj-NNN`，与数组顺序无关，可作为消费方锚点/映射键）、`chapter`（`{key, section}`，高中附录 A 的公式行带它）、`name` 条目名、`domain` 领域、`nodes` 关联篇目。`chapter` 与 `name`/`domain`/`nodes` 互斥：高中行只有 `chapter`，小学/初中行才有 `name`/`domain`/`nodes`——显示名用 `name || condition`，不要假设每条都有 `name`。

**`atlas-examples.json`**：`schema`、`columns`（固定列序 `scene` / `context` / `question` / `answer` / `solution`，`by_node` 的行按此下标取）、`graph_version`（与主契约同一次导出）、`examples_version`（本文件内容哈希，不含自身）、`counts`（`p` / `j` / `total`）、`by_node`（键为带学段前缀的 `ref`，值是例题行数组，只收有例题的节点）、`license`（授权边界）。

## 消费方义务

1. **不要整份读进上下文**。423.7 KB 全塞进对话既贵又干扰推理，必须用切片脚本取「1 篇 + 前后站 + 本学段术语 + 深链」这类小切片。
2. **按 `stages` + `defnBy` 取档**：讲初中「抛物线」要给 `defnBy.j`，不是 `defn`。
3. **版权**：`notice` 字段不是装饰。高中章节正文与 492 张配图来自第三方（踏雪寻牛·多练网），不在 MIT 内、仅个人非商业。消费方只能**链过去**，不得缓存、内嵌、改写成教学内容。
4. **深链默认 GitHub Pages**：`workbuddy.host` 子页有 sharecode cookie 门禁，直链会 403。`anchor.note` 里写了当前已上线的锚点语法，未上线的一律不要生成。
5. **先查 `schema` 再读内容**：`schema !== 1` 直接报错拒绝，不按旧结构尽力而为；`graph_version` 只做精确匹配 pin，不用来比较新旧或判断兼容。
