# -*- coding: utf-8 -*-
"""从三站正文抽取「术语 → 篇目」映射，补进中枢检索语料。

v3 的语料只收了作者标注的短语，正文里大量出现的方法名、人名、模型名都搜不到
（实测「穿根法」「对勾函数」「糖水不等式」全部落空）。这里用一份人工术语表
去正文里定位，把命中结果落成 terms.json，由 build.py 并入语料。

一次性脚本，产物 build/data/terms.json 入库，之后构建不再依赖正文解压。
"""
import io, os, re, json, base64, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
DATA = os.path.join(HERE, 'data')

# 术语表：数学家 / 方法名 / 定理名 / 模型名 / 易搜错的口语说法
TERMS = [
    # 数学家与史话
    '祖冲之', '祖暅', '刘徽', '赵爽', '杨辉', '秦九韶', '华罗庚', '陈景润',
    '欧拉', '柯西', '费马', '笛卡尔', '高斯', '莱布尼茨', '牛顿', '拉格朗日',
    '洛必达', '泰勒', '黎曼', '康托尔', '阿基米德', '毕达哥拉斯', '韦达',
    '棣莫弗', '伯努利', '帕斯卡', '拉马努金', '九章算术',
    # 方法与技巧
    '穿根法', '对勾函数', '糖水不等式', '分离常数', '点差法', '设而不求',
    '数形结合', '放缩', '齐次化', '极化恒等式', '韦达定理', '垂径定理',
    '梅涅劳斯', '塞瓦', '托勒密', '蝴蝶定理', '阿波罗尼斯圆', '蒙日圆',
    '奔驰定理', '九点圆', '欧拉线', '三垂线', '祖暅原理', '抽屉原理',
    '容斥原理', '鸽巢', '数学归纳法', '反证法', '分析法', '综合法',
    '换元法', '配方法', '待定系数', '因式分解', '十字相乘', '裂项',
    '错位相减', '倒序相加', '分组求和', '构造法', '类比推理', '合情推理',
    '演绎推理', '分类讨论', '整体代入', '降维', '消元', '加减消元',
    # 概念与对象
    '无穷小', '无穷大', '极限', '导数', '微分', '积分', '单调性', '奇偶性',
    '周期性', '对称性', '渐近线', '拐点', '极值', '最值', '零点', '判别式',
    '维恩图', '韦恩图', '数轴', '相反数', '绝对值', '倒数', '质数', '合数',
    '公因数', '公倍数', '循环小数', '无限不循环', '折扣', '利润', '利息',
    '税率', '浓度', '行程', '追及', '相遇', '流水', '工程', '年龄',
    '和差', '和倍', '差倍', '归一', '归总', '植树', '方阵', '鸡兔同笼',
    '盈亏', '牛吃草', '抽屉', '排列', '组合', '频率', '方差', '标准差',
    '中位数', '众数', '平均数', '箱线图', '直方图', '扇形图', '折线图',
    '条形图', '三视图', '展开图', '表面积', '体积', '容积', '棱柱', '棱锥',
    '圆柱', '圆锥', '正方体', '长方体', '扇形', '弧', '弦', '切线', '割线',
    '圆心角', '圆周角', '相似', '全等', '位似', '平移', '旋转', '轴对称',
    '中心对称', '勾股定理', '正弦', '余弦', '正切', '向量', '坐标',
    '椭圆', '双曲线', '抛物线', '数列', '等差', '等比', '递推', '通项',
    '随机变量', '正态分布', '二项分布', '超几何', '线性回归', '独立性检验',
    '条件概率', '全概率', '贝叶斯', '排列组合', '二项式', '复数', '虚数',
]

MAX_HITS = 28   # 命中超过这个篇数的词属于泛词，不进语料（否则等于没检索）


def primary_junior():
    """小学 / 初中：POINTS 里所有字符串字段拼成一篇正文"""
    out = {}
    for fn, pre in (('primary.html', 'p'), ('junior.html', 'j')):
        s = io.open(os.path.join(SRC, fn), encoding='utf-8').read()
        i = s.index('const POINTS =')
        j = s.index('[', i)
        depth, p, instr, esc = 0, j, False, False
        while p < len(s):
            c = s[p]
            if instr:
                if esc:
                    esc = False
                elif c == '\\':
                    esc = True
                elif c == '"':
                    instr = False
            else:
                if c == '"':
                    instr = True
                elif c == '[':
                    depth += 1
                elif c == ']':
                    depth -= 1
                    if depth == 0:
                        break
            p += 1
        for it in json.loads(s[j:p + 1]):
            out[pre + ':' + it['id']] = flat(it)
    return out


def flat(o):
    if isinstance(o, str):
        return o
    if isinstance(o, list):
        return ' '.join(flat(x) for x in o)
    if isinstance(o, dict):
        return ' '.join(flat(v) for v in o.values())
    return ''


def senior():
    """高中：解压 BODIES_GZ_B64，得到每章正文"""
    s = io.open(os.path.join(SRC, 'senior.html'), encoding='utf-8').read()
    i = s.index('BODIES_GZ_B64')
    a = s.index('"', s.index('=', i)) + 1
    b = s.index('"', a)
    raw = base64.b64decode(s[a:b])
    txt = zlib.decompress(raw, 16 + zlib.MAX_WBITS)
    bodies = json.loads(txt)
    return {'s:' + k: flat(v) for k, v in bodies.items()}


def main():
    corpus = {}
    corpus.update(primary_junior())
    corpus.update(senior())
    print('正文篇目：%d（小学初中 %d + 高中 %d）'
          % (len(corpus), sum(1 for k in corpus if k[0] in 'pj'),
             sum(1 for k in corpus if k[0] == 's')))

    terms = {}
    skipped = []
    for w in TERMS:
        # 排除嵌在其他概念中的同形子串，与 shared_qr.js 一致。
        patterns = {'复数': r'(?<![重反])复数', '方差': r'(?<!平)方差', '标准差': r'标准差(?!倍)'}
        match = re.compile(patterns.get(w, re.escape(w))).search
        hits = [k for k, body in corpus.items() if match(body)]
        if not hits:
            skipped.append(w)
            continue
        if len(hits) > MAX_HITS:
            skipped.append('%s(%d篇，过泛)' % (w, len(hits)))
            continue
        for k in hits:
            terms.setdefault(k, []).append(w)

    path = os.path.join(DATA, 'terms.json')
    io.open(path, 'w', encoding='utf-8').write(
        json.dumps(terms, ensure_ascii=False, separators=(',', ':'), sort_keys=True))
    total = sum(len(v) for v in terms.values())
    print('术语命中：%d 个词 / %d 篇 / %d 条挂载，%.1f KB'
          % (len(TERMS) - len(skipped), len(terms), total,
             os.path.getsize(path) / 1024))
    if skipped:
        print('未收录：', '、'.join(skipped[:14]))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
