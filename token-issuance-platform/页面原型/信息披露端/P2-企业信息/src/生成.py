"""阶段 2（WS-759）企业信息页面生成器：写出 P2-企业信息/src/画面.html（由 _shared/build.py 拼装为 P2-企业信息/企业信息.html）。

企业页的图表是按演示数据计算出的 SVG，手写容易与明细表对不上，所以统一由本脚本从同一份演示数据生成：
图表、指标块、完整月度统计表取同一组数，改数只改下方 DATA 区。_shared/build.py 会先运行各模块 src/生成.py 再拼装。

画面（data-screen）：
  issuers / issuers-missing / issuers-empty / issuers-fail                       发行企业列表
  issuer-b / issuer-c                                         企业乙、丙公开样例
  issuer / issuer-funder / issuer-revert / issuer-{split,stale,partial,repair,closed} 等企业页，见 README 画面清单
  issuer-connect* / issuer-wallet / issuer-wallet-stale         从企业页连接钱包、当前钱包（由 _shared/公共框架.html 的同名画面复制，背景换成企业页）
  fin-detail / fin-detail-public / fin-detail-revert            企业融资月度统计 · 完整月度统计表
  ops-detail / ops-detail-public / detail-fail                  企业经营月度统计 · 完整月度统计表、明细读取失败
页面数据均为演示数据。规则、校验与异常分支以 PRD v2.13 P2-企业信息 为准。
"""
import pathlib, re
from dataclasses import dataclass
from calendar import monthrange

SRC = pathlib.Path(__file__).resolve().parent            # 本模块 src/
SHARED = SRC.parent.parent / '_shared'
OUT = SRC / '画面.html'

# ======================= DATA（演示数据） =======================
GAP, PEND, NA = 'gap', 'pend', 'na'   # 来源没有该月数据 / 尚未形成 / 不适用

FIN_M = ['2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11']   # UTC 自然月，覆盖范围
FIN = {
    'proj':   [1, 0, 0, 1, 0, 0],          # 已成立项目数
    'dem':    [1, 0, 1, 0, 1, 0],          # 已发布需求数
    'loan':   [1, 0, 0, 1, 0, 1],          # 成功融资笔数（与首页发行企业卡一致）
    'prin':   [300000, 0, 0, 650000, 0, 800000],            # 成功融资本金 USDT
    'disb':   {'USDT': [300000, 0, 0, 0, 0, 800000], 'USDC': [0, 0, 0, 649870.5, 0, 0]},  # 实际放款金额，按结算币种
    'rp':     [0, 60000, 120000, 180000, 150000, 200000],   # 已还本金
    'ri':     [0, 2100, 4200, 6300, 5250, 7000],            # 已还利息
    'out':    [300000, 240000, 120000, 590000, 440000, 1040000],  # 月末未偿本金
    'od':     [(0, 0), (0, 0), (0, 0), (0, 0), (1, 90000), (0, 0)],  # 月末当前逾期（笔，未偿本金）
    'clr':    [0, 0, 0, 1, 0, 0],          # 当月结清
    'fix':    {4: '2026-11-20 11:00'},     # 2026-10 来源重新提供
}

OPS_M = ['2026-04', '2026-05', '2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11']  # 单据日期所属自然月
OPS_GAP = 3   # 2026-07 来源没有该月数据
def _g(v):  # 在缺口月份插入 GAP
    return v[:OPS_GAP] + [GAP] + v[OPS_GAP:]
def _c(v):   # 非 USD 币种：0 表示来源没有该币种的结果（显示“—”），不是确无发生
    return [None if x == 0 else x for x in v]
# 来源单据类型按 PRD v2.3 DISC-06-F05 的取值；计数项不分币种；金额为原币，按币种分列
# OPS[统计项] = [(来源单据类型, 计数列表或 None, {币种: 金额列表}) 或 (来源单据类型, NA)]
OPS = {
    '销售发票': [('主发票', _g([2, 3, 2, 3, 3, 3, 4]), {'USD': _g([350000, 400000, 330000, 480000, 290000, 520000, 450000]),
                                                     'CNY': _g(_c([0, 850000, 0, 0, 620000, 0, 900000])),
                                                     'NGN': _g(_c([0, 12000000, 0, 0, 0, 0, 9500000]))}),
                 ('外销订单', NA)],   # 外销没有发票层
    '销售回款': [('主发票收款', None, {'USD': _g([300000, 360000, 410000, 390000, 420000, 300000, 520000]),
                                     'CNY': _g(_c([0, 0, 850000, 0, 0, 620000, 0])),
                                     'NGN': _g(_c([0, 0, 12000000, 0, 0, 0, 0]))}),
                 ('外销收款', None, {'USD': _g([45000, 0, 38000, 0, 82000, 41000, 0])})],
    '销售': [('主合同', _g([3, 4, 3, 4, 3, 5, 4]), {'USD': _g([380000, 420000, 350000, 510000, 300000, 560000, 470000]),
                                                 'CNY': _g(_c([0, 850000, 0, 0, 620000, 0, 900000])),
                                                 'NGN': _g(_c([0, 12000000, 0, 0, 0, 0, 9500000]))}),
             ('外销订单', _g([1, 0, 1, 2, 1, 0, 1]), {'USD': _g([45000, 0, 38000, 82000, 41000, 0, 52000])})],
    '采购发票': [('主发票', _g([1, 2, 2, 2, 1, 2, 3]), {'USD': _g([240000, 300000, 240000, 310000, 190000, 380000, 340000]),
                                                     'CNY': _g(_c([0, 0, 0, 0, 0, 0, 300000]))}),
                 ('外采发票', _g([0, 1, 0, 1, 0, 1, 1]), {'USD': _g([0, 28000, 0, 36000, 0, 30000, 26000])})],
    '采购付款': [('主发票付款', None, {'USD': _g([200000, 280000, 260000, 300000, 210000, 330000, 360000])}),
                 ('外采付款', None, {'USD': _g([0, 28000, 0, 0, 36000, 0, 30000])})],
    '采购': [('主合同', _g([1, 2, 2, 2, 1, 3, 3]), {'USD': _g([260000, 310000, 240000, 330000, 190000, 400000, 350000]),
                                                 'CNY': _g(_c([0, 0, 0, 0, 0, 0, 300000]))}),
             ('外采订单', _g([0, 1, 0, 1, 0, 1, 1]), {'USD': _g([0, 28000, 0, 36000, 0, 30000, 26000])})],
}
UNIT = {'销售发票': '张', '采购发票': '张', '销售': '笔', '采购': '笔'}
OPS_GROUPS = [('销售与回款', ['销售发票', '销售回款', '销售']), ('采购与支付', ['采购发票', '采购付款', '采购'])]
# 客户数、供应商数按 月份 × 来源单据类型，不按币种拆分，不跨来源单据类型相加
CUST = {'客户数': [('主合同', _g([4, 5, 4, 6, 4, 6, 5])), ('外销订单', _g([1, 0, 1, 2, 1, 0, 1]))],
        '供应商数': [('主合同', _g([2, 3, 3, 3, 2, 4, 3])), ('外采订单', _g([0, 1, 0, 1, 0, 1, 1]))]}
# 折算 USD：每个币种按该月最后一日的汇率（1 单位原币 = x USD），该日没有公布时取之前最近一次；USD 按 1；None 为取不到汇率
RATE_SRC = '示例汇率来源（演示）'
RATES = {'2026-04': {'CNY': (0.13812, '2026-04-30'), 'NGN': (0.000652, '2026-04-30')},
         '2026-05': {'CNY': (0.13798, '2026-05-29'), 'NGN': None},          # 05-31 为周日，取之前最近一次；NGN 取不到汇率
         '2026-06': {'CNY': (0.13835, '2026-06-30'), 'NGN': (0.000648, '2026-06-30')},
         '2026-08': {'CNY': (0.13861, '2026-08-31'), 'NGN': (0.000655, '2026-08-31')},
         '2026-09': {'CNY': (0.13874, '2026-09-30'), 'NGN': (0.000661, '2026-09-30')},
         '2026-10': {'CNY': (0.13902, '2026-10-30'), 'NGN': (0.000659, '2026-10-30')},   # 10-31 为周六
         '2026-11': {'CNY': (0.13889, '2026-11-30'), 'NGN': (0.000664, '2026-11-30')}}

# 12 月单据原币、笔数及往来方。月内与整月样例的原币相同，整月才有已确认的月末汇率。
OPS_M.append('2026-12')
for stat, entries in {
    '销售发票': [(3, 315000, 80000, None)],
    '销售回款': [(None, 310000, None, None), (None, 50000)],
    '销售': [(4, 350000, 80000, None), (1, 55000)],
    '采购发票': [(2, 205000, 20000), (1, 24000)],
    '采购付款': [(None, 208000), (None, 24000)],
    '采购': [(3, 245000, 20000), (1, 24000)],
}.items():
    for (_, counts, amounts), (number, *values) in zip(OPS[stat], entries):
        if counts is not None:
            counts.append(number)
        for col, amount in zip(amounts.values(), values, strict=True):
            col.append(amount)
for cols, values in zip(CUST.values(), [(4,1), (3,1)]):
    for (_, col), count in zip(cols, values):
        col.append(count)
RATES['2026-12'] = {'CNY': (0.139, '2026-12-31'), 'NGN': (0.000668, '2026-12-31')}

def conv(stat, i):
    """某统计项某月的折算 USD：数值；GAP；('norate', [币种])。各币种原币合计 × 当月汇率后相加，最后取舍一次（6 位小数）。"""
    m = OPS_M[i]
    if i == OPS_GAP:
        return GAP
    total, miss = 0, []
    for row in OPS[stat]:
        if row[1] == NA:
            continue
        for c, vs in row[2].items():
            v = vs[i]
            if v is None:
                continue
            if c == 'USD':
                total += v
                continue
            r = RATES[m].get(c)
            if r is None:
                if c not in miss:
                    miss.append(c)
            else:
                total += v * r[0]
    return ('norate', miss) if miss else round(total, 6)

def cnt(stat, i):   # 某统计项某月跨来源单据类型的笔数／张数（不适用不计）
    return sum(row[1][i] for row in OPS[stat] if row[1] not in (NA, None))

WALLET = '0x8A…3F21'
SYNC_OK = '2026-12-29 10:00'
SYNC_OLD = '2026-12-28 10:00'
TZ8 = '（UTC+08:00）'

# ======================= 小工具 =======================
def money(v):
    if v == 0:
        return '0.00'
    s = f'{v:,.2f}'
    return s

def usd(v):   # 折算 USD：最多 6 位小数（已在 conv 中取舍），至少 2 位
    s = f'{v:,.6f}'.rstrip('0')
    whole, frac = s.split('.')
    return f'{whole}.{frac.ljust(2, "0")}'

def ic(name, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true"><use href="#{name}"/></svg>'

def lock_panel(href='#/issuer-connect', btn='连接钱包'):
    return (f'<div class="lock-panel">{ic("i-lock", "ic lk")}<b>权限不足</b>'
            f'<a class="pill solid" href="{href}">{btn}</a></div>')

def retry_box(target, back=''):
    action = f'<a class="pill" href="#/{back}">返回企业页</a>' if back else ''
    return (f'<div class="state-box"><div class="acts">{action}'
            f'<a class="pill solid" href="#/{target}">重新读取</a></div></div>')

def state_box(title, text, acts='', empty=False):
    cls = 'state-box empty' if empty else 'state-box'
    icon = ic('i-file') if empty else ic('i-alert')
    p = f'<p>{text}</p>' if text else ''
    a = f'<div class="acts">{acts}</div>' if acts else ''
    return f'<div class="{cls}">{icon}<div><b>{title}</b>{p}</div>{a}</div>'

def screen(sid, group, title, body, nav='issuers', **attrs):
    extra = ''.join(f' data-{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return (f'<div class="screen" data-screen="{sid}" data-nav="{nav}" data-group="{group}" data-title="{title}"{extra}>\n'
            f'{body}\n</div><!--/screen-->')

def crumbs(*items):
    out = ['<a href="#/home">首页</a>']
    for label, href in items[:-1]:
        out.append(f'<i>/</i><a href="#/{href}">{label}</a>')
    out.append(f'<i>/</i><span aria-current="page">{items[-1][0]}</span>')
    return '<nav class="crumbs" aria-label="位置">' + ''.join(out) + '</nav>'

def short(m):
    return m[5:]   # 月份刻度只写两位月份，中英文通用

# ======================= 图表 =======================
def nice_max(v):
    if v <= 0:
        return 4, 1
    import math
    raw = v / 4
    k = 10 ** math.floor(math.log10(raw))
    for f in (1, 2, 2.5, 5, 10):
        if f * k >= raw:
            step = f * k
            break
    return step * 4, step

def tick(v):
    if v >= 1e6:
        s = f'{v / 1e6:g}M'
    elif v >= 1e3:
        s = f'{v / 1e3:g}K'
    else:
        s = f'{v:g}'
    return s

def bar_chart(months, series, aria, unit, fmt=money, w=720, h=250):
    """series: [(名称, s1|s2, 值列表)]；值为数、0、GAP、PEND。"""
    L, R, T, B = 64, 12, 16, 30
    base = h - B
    vals = [v for _, _, vs in series for v in vs if isinstance(v, (int, float))]
    top, step = nice_max(max(vals) if vals else 0)
    sy = lambda v: base - (v / top) * (base - T)
    o = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{aria}">']
    for i in range(5):
        v = step * i
        y = sy(v)
        o.append(f'<line x1="{L}" x2="{w - R}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{L - 8}" y="{y + 4:.1f}" class="ax" text-anchor="end">{tick(v)}</text>')
    n = len(months)
    gw = (w - L - R) / n
    bw, gap = 21, 4
    total = len(series) * bw + (len(series) - 1) * gap
    for i, m in enumerate(months):
        gx = L + gw * i
        cx = gx + gw / 2
        states = {vs[i] for _, _, vs in series if isinstance(vs[i], str)}
        if GAP in states or PEND in states:
            st = GAP if GAP in states else PEND
            cls, txt = ('gapbox', '无数据') if st == GAP else ('pendbox', '尚未形成')
            tip = f'{m} · 来源没有该月数据' if st == GAP else f'{m} · 尚未形成'
            o.append(f'<rect x="{gx + 8:.1f}" y="{T}" width="{gw - 16:.1f}" height="{base - T}" rx="6" class="{cls}"><title>{tip}</title></rect>'
                     f'<text x="{cx:.1f}" y="{(T + base) / 2 + 4:.1f}" class="gapt" text-anchor="middle">{txt}</text>')
        else:
            x0 = cx - total / 2
            for j, (name, cls, vs) in enumerate(series):
                v = vs[i]
                x = x0 + j * (bw + gap)
                if isinstance(v, tuple):   # 缺少汇率，不形成折算 USD
                    # 无可折算金额时不赋予柱高。保留独立 title 供键盘与鼠标逐月读数。
                    o.append(f'<g class="rate-gap"><title>{m} · {name} 缺少 {"、".join(v[1])} 汇率</title>'
                             f'<text x="{x + bw / 2:.1f}" y="{base - 9}" class="gapt" text-anchor="middle">—</text></g>')
                elif v == 0:
                    o.append(f'<rect x="{x:.1f}" y="{base - 2}" width="{bw}" height="2" class="zero"><title>{m} · {name} 0 {unit}</title></rect>')
                else:
                    y = sy(v)
                    r = 4
                    o.append(f'<path d="M{x:.1f},{base}V{y + r:.1f}Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f}H{x + bw - r:.1f}Q{x + bw:.1f},{y:.1f} {x + bw:.1f},{y + r:.1f}V{base}Z" class="{cls}"><title>{m} · {name} {fmt(v)} {unit}</title></path>')
        o.append(f'<text x="{cx:.1f}" y="{h - 8}" data-month="{m}" class="ax" text-anchor="middle">{short(m)}</text>')
    o.append(f'<line x1="{L}" x2="{w - R}" y1="{base}" y2="{base}" class="base"/></svg>')
    return ''.join(o)

def line_chart(months, series, aria, unit, w=440, h=300):
    L, R, T, B = 34, 16, 14, 30
    base = h - B
    vals = [v for _, _, vs in series for v in vs if isinstance(v, (int, float))]
    top, step = nice_max(max(vals) if vals else 0)
    top, step = max(top, 4), max(step, 1)
    sy = lambda v: base - (v / top) * (base - T)
    n = len(months)
    gx = lambda i: L + (w - L - R) * (i + .5) / n
    o = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{aria}">']
    for i in range(5):
        v = step * i
        y = sy(v)
        o.append(f'<line x1="{L}" x2="{w - R}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{L - 8}" y="{y + 4:.1f}" class="ax" text-anchor="end">{v:g}</text>')
    cw = (w - L - R) / n
    for i, m in enumerate(months):
        st = {vs[i] for _, _, vs in series if not isinstance(vs[i], (int, float))}
        if st:
            gapst = GAP in st
            o.append(f'<rect x="{gx(i) - cw / 2 + 4:.1f}" y="{T}" width="{cw - 8:.1f}" height="{base - T}" rx="6" class="{"gapbox" if gapst else "pendbox"}"><title>{m} · {"来源没有该月数据" if gapst else "尚未形成"}</title></rect>'
                     f'<text x="{gx(i):.1f}" y="{(T + base) / 2 + 4:.1f}" class="gapt" text-anchor="middle">{"无数据" if gapst else "尚未形成"}</text>')
        o.append(f'<text x="{gx(i):.1f}" y="{h - 8}" data-month="{m}" class="ax" text-anchor="middle">{short(m)}</text>')
    for name, cls, vs in series:
        seg = []
        segs = []
        for i, v in enumerate(vs):
            if isinstance(v, (int, float)):
                seg.append(f'{gx(i):.1f},{sy(v):.1f}')
            else:
                if seg:
                    segs.append(seg)
                seg = []
        if seg:
            segs.append(seg)
        for s in segs:
            if len(s) > 1:
                o.append(f'<polyline points="{" ".join(s)}" class="ln {cls}"/>')
        for i, v in enumerate(vs):
            if isinstance(v, (int, float)):
                # 两个序列同值时外环仍然可见。
                radius = 6.5 if cls == 's1' and vs[i] == series[1][2][i] else 4.5
                o.append(f'<circle cx="{gx(i):.1f}" cy="{sy(v):.1f}" r="{radius}" class="dot {cls}"><title>{months[i]} · {name} {v} {unit}</title></circle>')
    o.append(f'<line x1="{L}" x2="{w - R}" y1="{base}" y2="{base}" class="base"/></svg>')
    return ''.join(o)

def mini_counts(months, items):
    """月度业务计数：每项一行，不相加。items: [(名称, 值列表)]"""
    out = ['<div class="mcs">']
    for name, vs in items:
        mx = max([v for v in vs if isinstance(v, (int, float))] + [1])
        cols = []
        for m, v in zip(months, vs):
            if v == 0:
                cols.append(f'<div class="mc-col"><i style="height:2px" class="z" title="{m} · {name} 0"></i><em>0</em><span>{m[5:]}</span></div>')
            else:
                cols.append(f'<div class="mc-col"><i style="height:{max(8, round(46 * v / mx))}px" title="{m} · {name} {v}"></i><em>{v}</em><span>{m[5:]}</span></div>')
        out.append(f'<div class="mc"><div class="mc-h"><span>{name}</span><b>{sum(vs)}</b></div><div class="mc-bars" style="grid-template-columns:repeat({len(months)},1fr)">{"".join(cols)}</div></div>')
    out.append('</div>')
    return ''.join(out)

def legend(*items):
    return '<div class="legend">' + ''.join(f'<span><i class="sw {c}"></i>{n}</span>' for n, c in items) + '</div>'

# ======================= 企业页片段 =======================
# 来源快照。每列仅保留每月一个结果，余额和逾期由来源直接给出。
def month_end(month):
    y, m = map(int, month.split('-'))
    return f'{month}-{monthrange(y, m)[1]}'

@dataclass(frozen=True)
class Snapshot:
    key: str
    through: str
    retrieved: str
    data: dict
    closed: bool = False
    old_principal: bool = False
    no_overdue: bool = False
    stale: bool = False

    @property
    def months(self):
        return FIN_M if self.key == 'd' else FIN_M + ['2026-12']

    @property
    def period(self):
        return f'{self.months[0]}-01 — {self.through}'

    @property
    def kind(self):
        return '整月' if self.closed else '月内'

    @property
    def period_kind(self):
        return '整月' if self.closed else '12 月（月内）'

def december(projects, requests, loans, principal, paid, interest, outstanding, overdue, settled, disbursed):
    last = dict(proj=projects, dem=requests, loan=loans, prin=principal, rp=paid, ri=interest,
                out=outstanding, od=overdue, clr=settled)
    return {**{k: FIN[k] + [v] for k, v in last.items()}, 'fix': FIN['fix'],
            'disb': {k: v + [disbursed if k == 'USDT' else 0] for k, v in FIN['disb'].items()}}

# 付清逾期利息前后，未偿本金保持不变。月初成功融资本金、逾期分别恢复。
prior = december(0, 0, 1, 120000, 0, 0, 1160000, (1, 120000), 0, 120000)
today = december(0, 0, 1, 120000, 0, 360, 1160000, (0, 0), 0, 120000)
full = december(0, 0, 2, 200000, 120000, 360, 1120000, (0, 0), 1, 200000)
partial = {**full, 'od': FIN['od'] + [None]}
DAILY = Snapshot('', '2026-12-28', SYNC_OK, today)
SPLIT = Snapshot("split", "2026-12-28", SYNC_OK, today)
OLD = Snapshot('stale', '2026-12-27', SYNC_OLD, prior, stale=True)
PART = Snapshot('partial', '2026-12-31', '2026-12-31 10:00',
                {**partial, 'prin': today['prin']}, True, old_principal=True, no_overdue=True)
REPAIR = Snapshot('repair', '2026-12-31', '2027-01-01 11:00', partial, True, no_overdue=True)
CLOSED = Snapshot('closed', '2026-12-31', '2027-01-01 12:00', full, True)

def tag(text):
    return f'<span class="flag stale">{text}</span>'

def as_of(date):
    return f'<span class="as-of"><span>截至</span> {date} (UTC)</span>'

OLD_PRINCIPAL_DATE = '2026-12-30'
INCOMPLETE = '<span class="na">不完整</span>'
UNAVAILABLE = '<span class="na">—</span>'

def principal_note():
    return (f'<span class="principal-note">{tag("未更新")} <span>月内</span>'
            f' {as_of(OLD_PRINCIPAL_DATE)}</span>')

def heading_numbers(x, funder, lock_href, lock_btn):
    data = x.data
    status = tag('未更新') if x.stale else ''
    if x.key == 'd':
        issuance = '<span data-en="Successful issuances on this site">成功发行笔数</span><b data-en="0">0<small>笔（本端）</small></b>'
    else:
        issuance = '<span>成功发行笔数</span><b>5<small>笔</small></b>'
    items = [f'<div class="hk">{issuance}</div>',
             f'<div class="hk"><span>累计成功融资笔数{status}</span><b>{sum(data["loan"])}<small>笔</small></b></div>']
    if not funder:
        items.append(f'<div class="hk-access">{lock_panel(lock_href, lock_btn)}</div>')
        return ''.join(items)

    # 跨月未确认的旧值不参与完整合计。总览只呈现结果和状态，业务日期见原有明细。
    principal = INCOMPLETE if x.old_principal else f'{money(sum(data["prin"]))}<small>USDT</small>'
    principal_status = tag('未更新') if x.old_principal else status
    items.append(f'<div class="hk"><span>累计成功融资本金{principal_status}</span><b>{principal}</b></div>')
    od = UNAVAILABLE if x.no_overdue else f'<strong>{data["od"][-1][0]} 笔</strong>'
    items.append(f'<div class="hk"><span>未偿本金{status}</span><b>{money(data["out"][-1])}<small>USDT</small></b>'
                 f'<em><span>逾期笔数</span> {od}</em></div>')
    return ''.join(items)

def hero(funder=True, x=DAILY, name='企业甲（演示）', av='甲', eyebrow='ISSUER · 原发行企业', fields=None,
         lock_href='#/issuer-connect', lock_btn='连接钱包'):
    # 企业页整页只标一个最近成功取得时间，按企业信息 DISC-06-A49：取各项中最早的一个；未更新时回到较早的时间
    # 跨月的两次重读只恢复受限数据，公众时刻保持不变。
    got = x.retrieved
    if x.closed and x.key != 'd':
        # 演示时间均为 UTC+08:00。公开批次在两次受限重读后仍是 10:00。
        public_at = '2027-01-01 10:00'
        got = min(public_at, x.retrieved) if funder else public_at
    if fields is None:
        fields = [('英文名称', 'Enterprise A (Demo) Limited'), ('注册国家或地区', '中国香港'),
                  ('注册地址', '香港中环示例道 1 号示例大厦 18 楼（演示）')]   # 州／省来源未提供，不展示
        if funder:   # 企业编号、企业登记号码按企业内部标识脱敏，保留后 4 位；业务角色为来源企业档案的枚举值（债权人、债务人），随界面语言显示
            fields += [('企业编号', '<span class="mask">********3821</span>'), ('企业登记号码', '<span class="mask">*****5521</span>'),
                       ('业务角色', '债权人')]
    f = ''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k, v in fields)
    kpis = heading_numbers(x, funder, lock_href, lock_btn)
    return (f'<section class="ihero"><div class="ih-top"><svg class="issuer-art" aria-hidden="true"><use href="#issuer-wave"/></svg><div class="ih-id"><span class="i-avatar xl inv" aria-hidden="true">{av}</span>'
            f'<div><span class="eyebrow-d">{eyebrow}</span><h1>{name}</h1></div></div>'
            f'<span class="ih-time"><span>平台最近成功取得</span><b>{got}{TZ8}</b></span></div>'
            f'<div class="ih-f">{f}</div><div class="hkpis">{kpis}</div></section>')

def sec_head(idx, title, meta, link=''):
    meta = f'<p class="sec-meta">{meta}</p>' if meta else ''
    return (f'<div class="sec-t"><div><span class="idx">{idx}</span><h2>{title}</h2>{meta}</div>{link}</div>')

def financing_retry(x, funder, detail=False):
    # 同一批融资数据在总览与统计区只重读一次。独立表保留自己的入口。
    if x.stale:
        target = 'fin-detail' if detail else 'issuer'
    elif funder and x.no_overdue:
        stage = 'repair' if x.old_principal else 'closed'
        target = ('fin-detail-' if detail else 'issuer-') + stage
    else:
        return ''
    return f'<a class="pill" href="#/{target}">重新读取</a>'

def fin_section(funder=True, x=DAILY, lock_href='#/issuer-connect', lock_btn='连接钱包'):
    f = x.data
    detail = 'fin-detail' + ('-' + x.key if x.key else '')
    if not funder:
        detail += '-public'
    link = f'<a class="link" href="#/{detail}">查看全部明细 →</a>'
    status = tag('未更新') if x.stale else ''
    link = f'<div class="read-actions">{status}{financing_retry(x, funder)}{link}</div>'
    period = f'<div class="pbar"><span>统计月份</span><span class="pselect">{x.months[0]} — {x.months[-1]}</span></div>'
    counts = ('<div class="panel"><div class="chart-h"><b>月度业务计数</b><span class="unit">笔</span></div>'
              + mini_counts(x.months, [('已成立项目数', f['proj']), ('已发布需求数', f['dem']), ('成功融资笔数', f['loan'])]) + '</div>')
    if funder:
        def tile(label, value, unit=''):
            suffix = f'<small>{unit}</small>' if unit else ''
            return f'<div class="kv"><span>{label}</span><b>{value}{suffix}</b></div>'
        principal = tile('成功融资本金', INCOMPLETE) if x.old_principal else tile('成功融资本金', money(sum(f['prin'])), 'USDT')
        disb = ''.join(f'<b>{money(sum(v))}<small>{c}</small></b>' for c,v in f['disb'].items())
        tiles = ('<p class="cap">期间小计</p><div class="ctiles c4">' + principal
                 + tile('已还本金', money(sum(f['rp'])), 'USDT') + tile('已还利息', money(sum(f['ri'])), 'USDT')
                 + tile('结清笔数', sum(f['clr']), '笔') + '</div>'
                 + f'<div class="kv multi"><span>实际放款金额</span><div>{disb}</div></div>')
        od = (tile('逾期笔数', UNAVAILABLE) + tile('逾期业务未偿本金', UNAVAILABLE) if x.no_overdue
              else tile('逾期笔数', f['od'][-1][0], '笔') + tile('逾期业务未偿本金', money(f['od'][-1][1]), 'USDT'))
        tiles += (f'<p class="cap">{x.through} (UTC) · <span>日末</span></p><div class="ctiles c3">'
                  + tile('未偿本金', money(f['out'][-1]), 'USDT') + od + '</div>')
        chart = ('<div class="chart-box"><div class="chart-h"><b>月度成功融资本金与已还本金</b>'
                 + legend(('成功融资本金', 's1'), ('已还本金', 's2')) + '<span class="unit">USDT</span></div>'
                 + (f'<p class="note"><span>12 月成功融资本金</span> · {principal_note()}</p>' if x.old_principal else '')
                 + bar_chart(x.months, [('成功融资本金', 's1', f['prin']), ('已还本金', 's2', f['rp'])], '成功融资本金与已还本金，按月，单位 USDT', 'USDT') + '</div>')
        left = f'<div class="panel">{tiles}{chart}</div>'
    else:
        left = '<div class="panel">' + lock_panel(lock_href, lock_btn) + '</div>'
    return (f'<section class="sec">{sec_head("01 · FINANCING", "企业融资月度统计", "", link)}{period}'
            f'<div class="g2">{left}{counts}</div></section>')

OPS_BASIS = f'<span>折算 USD · 月末汇率</span> · <span>{RATE_SRC}</span>'

def ops_meta(x, pending=True):
    through = '2026-12-31' if x.closed else '2026-12-28'
    return f'2026-04-01 — {through} (UTC+08:00)' + (' · <span>2027-01 尚未形成</span>' if pending and x.closed else '')

def ops_section(funder=True, x=DAILY, fail=False, lock_href='#/issuer-connect', lock_btn='连接钱包'):
    meta = '<span>直接交易方</span> · <span>' + ops_meta(x) + '</span>'
    suffix = '-' + x.key if x.key else ''
    if not funder:
        suffix += '-public'
    link = f'<a class="link" href="#/ops-detail{suffix}">查看全部明细 →</a>'
    if fail:
        return (f'<section class="sec">{sec_head("02 · OPERATIONS", "企业经营月度统计", "")}'
                + retry_box('issuer') + '</section>')
    gap = '2026-07 无数据，期间未合计' if funder else '2026-07 无数据'
    chips = ('<div class="pbar"><span>统计月份</span><span class="pselect">2026-04 — 2026-12</span>'
             f'<span class="ops-gap">{gap}</span></div>')
    last = len(OPS_M) - (1 if x.closed else 2)
    # 折算展示只引用已定稿的整月列，月内汇率口径待定。
    plot_height = 400 if funder else 300
    cust = (f'<div class="panel" data-panes><div class="chart-h"><b>月度客户数与供应商数</b><span class="unit">2026-04 — 2026-12 · <span>{x.period_kind}</span> · <span data-en="Companies">家</span></span></div>'
            '<div class="pbar in" role="group" aria-label="来源单据类型"><span>来源单据类型</span>'
            '<button class="fchip" type="button" aria-pressed="true" data-pane="main">主合同</button>'
            '<button class="fchip" type="button" aria-pressed="false" data-pane="pair">外销订单 · 外采订单</button></div>'
            # 两种选择各一张图：主合同；客户数取外销订单、供应商数取外采订单（每条线仍只对应一种来源单据类型，不相加）
            '<div data-pane-id="main">' + legend(('客户数', 's1'), ('供应商数', 's2'))
            + line_chart(OPS_M, [('客户数', 's1', CUST['客户数'][0][1]), ('供应商数', 's2', CUST['供应商数'][0][1])], '客户数与供应商数，主合同，按月', '家', h=plot_height)
            + '</div><div data-pane-id="pair" hidden>' + legend(('客户数（外销订单）', 's1'), ('供应商数（外采订单）', 's2'))
            + line_chart(OPS_M, [('客户数', 's1', CUST['客户数'][1][1]), ('供应商数', 's2', CUST['供应商数'][1][1])], '客户数（外销订单）与供应商数（外采订单），按月', '家', h=plot_height)
            + '</div></div>')
    if funder:
        def tile(stat, core=False):
            v = conv(stat, last)
            amt = f'缺少 {"、".join(v[1])} 汇率' if isinstance(v, tuple) else usd(v)
            u = UNIT.get(stat)
            if u:
                n = cnt(stat, last)
                en_count = f'{n} {"invoices" if u == "张" else "documents"}'
                body = f'<b><span class="ops-count" data-en="{en_count}">{n} {u}</span><small>{amt}</small></b>'
            else:
                body = f'<b>{amt}</b>'
            return f'<div class="kv{" core" if core else ""}"><span>{stat}</span>{body}</div>'
        tiles = ''.join('<div class="ops-grp"><h3>' + g + '</h3><div class="ctiles c3">'
                        + ''.join(tile(st, k == 0) for k, st in enumerate(items)) + '</div></div>' for g, items in OPS_GROUPS)
        si = [conv('销售发票', i) for i in range(last + 1)]
        pi = [conv('采购发票', i) for i in range(last + 1)]
        miss = [(OPS_M[i], v[1]) for i, v in enumerate(si) if isinstance(v, tuple)]
        chart = (f'<div class="chart-box"><div class="chart-h"><b>月度销售发票与采购发票金额</b>' + legend(('销售发票', 's1'), ('采购发票', 's2'))
                 + '<span class="unit">折算 USD</span></div>'
                 + bar_chart(OPS_M[:last+1], [('销售发票', 's1', si), ('采购发票', 's2', pi)], '销售发票与采购发票金额，按月，单位 折算 USD', '折算 USD', fmt=usd) + '</div>')
        nr = ''.join(f'<p class="note">{m} 销售发票缺少 {"、".join(c)} 汇率</p>' for m, c in miss)
        current = ''
        if not x.closed:
            def count_tile(st, unit):
                value = '未合计' if x is SPLIT and st == '销售' else f'{cnt(st, -1)}<small>{unit}</small>'
                return f'<div class="kv"><span>{st}</span><b>{value}</b></div>'
            values = ''.join(count_tile(st, u) for st, u in UNIT.items())
            heading = '12 月累计' if x is SPLIT else '12 月累计至 28 日'
            current = f'<div class="ops-grp"><h3>{heading}</h3><div class="ctiles c4">{values}</div></div>'
            if x is SPLIT:
                current += '<p class="note">销售 · 主合同 12-27 / 外销订单 12-28 · 其余各项 12-28</p>'
        left = (f'<div class="panel">{current}<p class="cap">{OPS_M[last]} · <span>整月</span> · {OPS_BASIS}</p>{tiles}'
                f'<p class="cap">2026-04 — {OPS_M[last]} · 整月</p>'
                f'{chart}{nr}</div>')
    else:
        left = '<div class="panel">' + lock_panel(lock_href, lock_btn) + '</div>'
    return (f'<section class="sec">{sec_head("02 · OPERATIONS", "企业经营月度统计", meta, link)}{chips}'
            f'<div class="g2">{left}{cust}</div></section>')

def token_section(funder=True, lock_href='#/issuer-connect', lock_btn='连接钱包'):
    link = '<a class="link" href="#/tokens-issuer">查看该企业代币（5）→</a>'
    tok = ('<div class="panel"><div class="chart-h"><b>企业代币统计</b><span class="unit">累计值自 2025-09-12 起 · 时点值 2026-11-30 23:59:59（UTC）</span></div>'
           '<div class="ctiles c2"><div class="kv"><span>成功发行笔数</span><b>5 笔</b></div>'
           '<div class="kv"><span>时点未销毁代币笔数</span><b>4 笔</b></div></div>'
           '<div class="ctiles c2 issuer-totals">'
           '<div class="kv"><span>累计铸造数量</span><b>2,300,000.000001</b></div>'
           '<div class="kv"><span>累计销毁数量</span><b>450,000.000000</b></div>'
           '<div class="kv"><span>当前未销毁数量</span><b>1,850,000.000001</b></div>'
           '<div class="kv"><span>当前代币价值（USD）</span><b>1,850,000.000001</b></div>'
           '</div></div>')
    if funder:
        # 甲：6 条记录拆到各去向（原合计 1,180,000.00 USD · 2026-11-30；已解押退回那条即代币详情 A 中缺少价值的 PL-…0409）
        pledge = pledge_panel([0, (4, [('1,000,000.00', 'USD', '2026-11-30')]), (1, [('180,000.00', 'USD', '2026-11-30')]),
                               0, (1, [], 1), 0], tokens=3)
    else:
        pledge = ('<div class="panel"><div class="chart-h"><b>质押摘要</b></div>'
                  + lock_panel(lock_href, lock_btn) + '</div>')
    return (f'<section class="sec">{sec_head("03 · TOKENS & PLEDGE", "代币与质押", "", link)}'
            f'<div class="g2 even">{tok}{pledge}</div></section>')

# 质押摘要（DISC-06-F04、A20，企业信息 v2.6）：六类当前去向分别呈现记录数与质押价值；
# 每类去向内按币种 × 计价时点分列，不形成跨去向的总值；缺少价值的记录不补算，在该去向中标明。
PL_DEST = ['质押上链处理中', '已计入有效质押', '已质押但不计入有效质押', '解押处理中', '已解押退回', '已释放待提取']

def pledge_panel(rows, tokens):
    """rows 与 PL_DEST 一一对应：0 表示没有记录；否则 (记录数, [(金额, 币种, 计价时点), …], 缺少价值的记录数)"""
    trs = []
    for name, r in zip(PL_DEST, rows):
        if not r:
            trs.append(f'<tr class="void"><td>{name}</td><td class="n">0 条</td><td class="n">—</td></tr>')
            continue
        n, vals, miss = (r + (0,))[:3]
        cell = ''.join(f'<span class="pl-v">{a}<small>{c} · 计价时点 {d}</small></span>' for a, c, d in vals)
        if miss:
            cell += f'<span class="pl-miss">{miss} 条缺少价值</span>'
        trs.append(f'<tr><td>{name}</td><td class="n">{n} 条</td><td class="n">{cell}</td></tr>')
    return ('<div class="panel"><div class="chart-h"><b>质押摘要</b><span class="unit">本企业项目</span></div>'
            '<div class="tbl-x"><table class="ltable pl-t"><thead><tr><th>当前去向</th><th class="n">记录</th><th class="n">质押价值</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>'
            f'<p class="pl-sum"><span>质押代币笔数</span><b>{tokens} 笔</b></p>'
            '</div>')

def page(body, crumb_items, top=''):
    nav = crumbs(*crumb_items) if crumb_items else ''   # 一级导航页（发行企业列表）不展示面包屑
    return f'{top}<div class="wrap page">{nav}{body}</div>'

ISSUER_CRUMB = [('发行企业', 'issuers'), ('企业甲（演示）', '')]

# ======================= 发行企业列表 =======================
S = []
S.append('<!-- 企业信息（DISC-06）：阶段 2（WS-759）。本文件由 src/生成.py 生成，请改生成器，勿手改。 -->')
list_head = '<div class="page-head"><div><h1>发行企业</h1></div></div>'

def issuer_list(cards):
    return page(list_head + f'<div class="issuers whole">{cards}</div>', [])

# 沿用共用卡片的已有样例，各卡独立路由。只有甲有完整的两类月度统计。
CARDS = (SHARED / 'parts/issuer-cards.html').read_text(encoding='utf-8').split('</article>')
if len(CARDS) != 4 or '企业甲（演示）' not in CARDS[1]:
    raise ValueError('请核对发行企业卡顺序')
PREVIEWS = ((0, 'issuer-c', '丙', '阿联酋'), (2, 'issuer-b', '乙', '新加坡'))

# 甲的代币筛选不能用作乙或丙的筛选。共用卡提供各自的筛选页后，两个入口都沿用它。
for i, target, av, country in PREVIEWS:
    if f'企业{av}（演示）' not in CARDS[i] or country not in CARDS[i]:
        raise ValueError(f'请核对企业{av}样例')
    CARDS[i] = re.sub(r'(<a class="ec-cover" href="#/)[^"]+', rf'\g<1>{target}', CARDS[i])
    CARDS[i] = CARDS[i].replace('href="#/tokens-issuer"', 'href="#/tokens-dd-issuer"')

def list_cards(missing=False):
    cards = CARDS.copy()
    if missing:
        field = '<b>3</b><span>已发布需求数</span>'
        if cards[1].count(field) != 1:
            raise ValueError('请核对企业甲的需求样本')
        footer = '<div class="ec-foot">'
        cards[1] = cards[1].replace(field, '<b>—</b><span>已发布需求数</span>').replace(
            footer, footer + '<a class="ec-retry" href="#/issuers">重新读取</a>')
    return '</article>'.join(cards)

S.append(screen('issuers', '发行企业列表', '默认（公众与已连接相同）', issuer_list(list_cards())))
S.append(screen('issuers-missing', '发行企业列表', '企业甲 · 需求数无旧值', issuer_list(list_cards(missing=True))))
S.append(screen('issuers-empty', '发行企业列表', '空 · 尚无已披露的发行企业',
                page(list_head + state_box('暂无发行企业', '', '<a class="pill" href="#/home">返回首页</a>', empty=True), [])))
S.append(screen('issuers-fail', '发行企业列表', '整表读取失败', page(list_head + retry_box('issuers'), [])))

# ======================= 企业页 =======================
def issuer_body(funder, x=DAILY, **kw):
    controls = dict(lock_href=kw.get('lock_href', '#/issuer-connect'), lock_btn=kw.get('lock_btn', '连接钱包'))
    return (hero(funder=funder, x=x, **controls)
            + fin_section(funder, x, **controls)
            + ops_section(funder, x, fail=kw.get('fail', False), **controls)
            + token_section(funder, **controls))

S.append(screen('issuer', '企业页', '默认 · 公众', page(issuer_body(False), ISSUER_CRUMB), connect='issuer-connect'))
S.append(screen('issuer-funder', '企业页', '已连接 · 可查看全部', page(issuer_body(True), ISSUER_CRUMB),
                wallet=WALLET, wallet_panel='issuer-wallet'))
revert = (f'<div class="revert" role="status">{ic("i-alert")}<span><b>资格暂无法确认，仅显示公开内容。</b>'
          f'身份资料最近成功取得 2026-12-09 09:00{TZ8}。</span><a class="pill" href="#/issuer-wallet-stale">查看当前身份</a></div>')
S.append(screen('issuer-revert', '企业页', '暂时无法确认可查看的内容 · 仅显示公开内容',
                page(revert + issuer_body(False, lock_href='#/issuer-wallet-stale', lock_btn='查看当前身份'), ISSUER_CRUMB),
                wallet=WALLET, wallet_panel='issuer-wallet-stale'))
# 展开乙和丙时只用共用卡已有的企业资料、计数和六个月结果，避免借用甲的档案和金额。
def issuer_preview(card, av, country):
    name = f'企业{av}（演示）'
    counts = re.findall(r'<b>([0-9]+)</b><span>([^<]+)</span>', card)
    series = [int(v) for v in re.findall(r'<em>([0-9]+)</em>', card)]
    if len(counts) != 3 or len(series) != len(FIN_M):
        raise ValueError(f'请核对{name}的公开计数')
    tiles = ''.join(f'<div class="kv"><span>{label}</span><b>{v}</b></div>' for v, label in counts)
    header = (f'<section class="ihero"><div class="ih-top"><svg class="issuer-art" aria-hidden="true"><use href="#issuer-wave"/></svg>'
              f'<div class="ih-id"><span class="i-avatar xl inv" aria-hidden="true">{av}</span>'
              f'<div><span class="eyebrow-d">ISSUER · 原发行企业</span><h1>{name}</h1></div></div>'
              f'<span class="ih-time"><span>平台最近成功取得</span><b>{SYNC_OK}{TZ8}</b></span></div>'
              f'<div class="ih-f"><div><span>注册国家或地区</span><b>{country}</b></div></div>'
              f'<div class="ctiles c3">{tiles}</div></section>')
    token_route = re.search(r'class="ec-foot">\s*<a href="#/([^"]+)"', card).group(1)
    link = f'<a class="link" href="#/{token_route}">查看该企业代币（{counts[0][0]}）→</a>'
    panel = ('<section class="sec">' + sec_head('01 · FINANCING', '企业融资月度统计', '', link)
             + f'<div class="pbar"><span>统计月份</span><span class="pselect">{FIN_M[0]} — {FIN_M[-1]}</span></div>'
             + '<div class="panel">' + mini_counts(FIN_M, [('成功融资笔数', series)]) + '</div></section>')
    return page(header + panel, [('发行企业', 'issuers'), (name, '')])

for idx, target, av, country in PREVIEWS:
    S.append(screen(target, '企业页', f'企业{av} · 公开摘要', issuer_preview(CARDS[idx], av, country)))

STAGES = [(SPLIT, '经营 · 来源截至日不同'), (OLD, '融资未更新 · 付息前'), (PART, '跨月 · 部分失败'), (REPAIR, '跨月 · 本金已恢复'), (CLOSED, '跨月 · 整月已确认')]

for x, label in STAGES:
    S.append(screen('issuer-' + x.key, '企业页', label, page(issuer_body(True, x), ISSUER_CRUMB),
                    wallet=WALLET, wallet_panel='issuer-wallet'))
    # 权限变化只切换可见字段，期间和来源状态仍对应同一静态样本。
    sid = 'issuer-' + x.key + '-public'
    S.append(screen(sid, '企业页', label + ' · 资格变化',
                    page(issuer_body(False, x), ISSUER_CRUMB), connect='issuer-connect'))
S.append(screen('issuer-fail', '企业页', '整区读取失败 · 经营统计', page(issuer_body(True, fail=True), ISSUER_CRUMB),
                wallet=WALLET, wallet_panel='issuer-wallet'))
S.append(screen('issuer-fail-public', '企业页', '经营统计未取得 · 公开范围',
                page(issuer_body(False, fail=True), ISSUER_CRUMB), connect='issuer-connect'))
S.append(screen('issuer-empty', '企业页', '空 · 企业暂无可读披露内容',
                page('<div class="page-head"><div><h1>企业乙（演示）</h1></div></div>'
                     + state_box('该企业当前没有可读的披露内容', '', '<a class="pill" href="#/issuers">返回发行企业列表</a>', empty=True),
                     [('发行企业', 'issuers'), ('企业乙（演示）', '')])))
S.append(screen('issuer-missing', '企业页', '企业不可读（不存在或未纳入披露）',
                page(state_box('无法阅读该企业', '', '<a class="pill" href="#/issuers">返回发行企业列表</a>'),
                     [('发行企业', 'issuers'), ('企业', '')])))

# 从代币详情质押分区进入的实际融资企业（本端无成功发行记录），定位到融资统计
nd_fields = [('英文名称', 'Enterprise D Trading Co. <span class="src">运营维护</span><br>Enterprise D Trading Company Ltd. <span class="src">企业填写</span>'),
             ('注册国家或地区', '新加坡'), ('注册地址', '新加坡示例路 8 号（演示）')]
nd_ops = (f'<section class="sec">{sec_head("02 · OPERATIONS", "企业经营月度统计", "")}'
          + state_box('暂无经营统计结果', '', empty=True) + '</section>')
# 从代币进入后资格回退仍停留在丁，撤下受限角色和项目上下文。

# 阶段 3（WS-760）：资金方从代币详情质押分区“查看 企业丁 企业融资月度统计”进入，同一企业的资金方画面
ND = {'loan': [0, 1, 0, 0, 1, 0], 'prin': [0, 450000, 0, 0, 500000, 0], 'rp': [0, 0, 0, 90000, 90000, 90000],
      'ri': [0, 0, 0, 3150, 3150, 3150], 'out': [0, 450000, 450000, 360000, 770000, 680000], 'clr': [0] * 6,
      'disb': {'USDT': [0, 450000, 0, 0, 500000, 0]}}
ND.update(proj=[0, 1, 0, 0, 0, 0], dem=[1, 0, 0, 1, 0, 0], od=[(0, 0)] * 6, fix={})
OTHER = Snapshot('d', '2026-11-30', '2026-12-01 10:00', ND, True)
nd_pledge = ('<section class="sec">' + sec_head('03 · TOKENS &amp; PLEDGE', '代币与质押', '')
             # 丁：4 条记录拆到各去向（原合计 1,240,000.00 USD · 2026-11-30）
             + pledge_panel([(1, [('240,000.00', 'USD', '2026-11-30')]), (3, [('1,000,000.00', 'USD', '2026-11-30')]), 0, 0, 0, 0], tokens=3)
             + '</section>')
S.append(screen('issuer-nonissuer-funder', '企业页', '从代币详情进入的实际融资企业 · 无发行记录 · 已连接',
                page(hero(funder=True, name='企业丁（演示）', av='丁', eyebrow='ENTERPRISE · 实际融资企业',
                            fields=nd_fields + [('企业编号', '<span class="mask">********0417</span>'), ('企业登记号码', '<span class="mask">*****7732</span>'), ('业务角色', '融资企业')], x=OTHER)
                     + fin_section(x=OTHER) + nd_ops + nd_pledge,
                     [('代币', 'tokens'), ('示例应收代币 A', 'token-funder'), ('企业丁（演示）', '')]),
                wallet=WALLET, wallet_panel='issuer-wallet'))

S.append(screen('issuer-nonissuer', '企业页', '企业丁 · 资格变化后仅公开内容',
                page(hero(False, OTHER, name='企业丁（演示）', av='丁', eyebrow='', fields=nd_fields)
                     + fin_section(False, OTHER) + nd_ops
                     + '<section class="sec">' + sec_head('03 · TOKENS &amp; PLEDGE','代币与质押','')
                     + lock_panel() + '</section>',
                     [('企业丁（演示）','')]), connect='issuer-connect'))

# ======================= 完整月度统计表 =======================
def fin_table(funder, x):
    f = x.data
    headers = ['已成立项目数','已发布需求数','成功融资笔数']
    groups = [('计数 · 笔', 3)]
    if funder:
        groups += [('记账 · USDT', 5), ('履约计数 · 笔', 2), ('实际放款金额', len(f['disb']))]
        headers += ['成功融资本金','已还本金','已还利息','未偿本金','逾期业务未偿本金','逾期笔数','当月结清', *f['disb']]
    head = ('<tr><th rowspan="2" class="stick">月份</th><th rowspan="2">统计截至日</th><th rowspan="2">结果类型</th>'
            + ''.join(f'<th class="grp" colspan="{n}">{t}</th>' for t,n in groups) + '</tr><tr>'
            + ''.join(f'<th>{t}</th>' for t in headers) + '</tr>')
    def cells(i, total=False):
        def val(series):
            return sum(series) if total else series[i]
        values = [val(f[k]) for k in ('proj','dem','loan')]
        if funder:
            end = '<span class="eom">期末</span>' if total else ''
            principal = money(val(f['prin']))
            if i == -1 and x.old_principal:
                principal = INCOMPLETE if total else principal + principal_note()
            od = f['od'][i]
            values += [principal, money(val(f['rp'])), money(val(f['ri'])), end + money(f['out'][i]),
                       end + money(od[1]) if od else UNAVAILABLE, end + str(od[0]) if od else UNAVAILABLE,
                       val(f['clr']), *[money(val(v)) for v in f['disb'].values()]]
        return ''.join(f'<td>{v}</td>' for v in values)
    rows = []
    if x.closed and x.key != 'd':
        rows.append(f'<tr class="pend"><th class="stick">2027-01</th><td colspan="{len(headers)+2}">尚未形成</td></tr>')
    for i in range(-1, -len(x.months)-1, -1):
        m = x.months[i]
        date, kind = (x.through, x.kind) if i == -1 else (month_end(m), '整月')
        fix = f['fix'].get(len(x.months)+i)
        note = f'<span class="fix">已更正<br>{fix}{TZ8}</span>' if fix else ''
        if i == -1 and x.no_overdue and funder:
            kind = '部分整月结果'
        if i == -1 and x.stale:
            kind = f'<span>{kind}</span> ' + tag('未更新')
        rows.append(f'<tr><th class="stick">{m}{note}</th><td>{date}</td><td>{kind}</td>{cells(i)}</tr>')
    subtotal_status = tag('未更新') if x.stale else ''
    foot = f'<tfoot><tr><th class="stick">期间小计</th><td colspan="2">{subtotal_status}</td>{cells(-1, True)}</tr></tfoot>'
    return f'<div class="tbl-wrap" tabindex="0" role="region" aria-label="企业融资月度统计完整表"><table class="mtable"><thead>{head}</thead><tbody>{"".join(rows)}</tbody>{foot}</table></div>'

def _rows_frame(ncol, body_for_month, x, split=False, amounts=False):
    rows = []
    if x.closed:
        rows.append(f'<tr class="pend mstart"><th class="stick">2027-01</th><td colspan="{ncol + 1}">尚未形成</td></tr>')
    for i in reversed(range(len(OPS_M))):
        m = OPS_M[i]
        if i == OPS_GAP:
            rows.append(f'<tr class="gap mstart"><th class="stick">{m}</th><td colspan="{ncol + 1}">无数据</td></tr>')
        else:
            partial = m == '2026-12' and not x.closed
            date = ('分来源' if split else '2026-12-28') if partial else month_end(m)
            kind = '月内' if partial else '整月'
            if amounts and partial:
                kind = '月内未折算'
            rows.append(f'<tr class="mstart"><th class="stick">{m}</th><td>{date}</td><td>{kind}</td>{body_for_month(i)}</tr>')
    return rows

def stat_table(stat, x):
    """一个金额统计项：月份 × 来源单据类型 × 币种（原币），另附当月折算 USD 合计。"""
    u = UNIT.get(stat)
    h1, h2, ncol = '<tr><th rowspan="2" class="stick">月份</th><th rowspan="2">统计截至日</th><th rowspan="2">结果类型</th>', '<tr>', 1
    for row in OPS[stat]:
        t = row[0]
        if row[1] == NA:
            h1 += f'<th rowspan="2" class="grp">{t}</th>'
            ncol += 1
            continue
        cs = list(row[2])   # 只列该来源单据类型出现过的币种
        k = (1 if u else 0) + len(cs)
        h1 += f'<th colspan="{k}" class="grp">{t}</th>'
        h2 += (f'<th>{u}数</th>' if u else '') + ''.join(f'<th>{c}</th>' for c in cs)
        ncol += k
    h1 += '<th rowspan="2" class="conv">整月合计<br>折算 USD</th></tr>'
    h2 += '</tr>'
    ncol += 1
    def body(i):
        c = ''
        for row in OPS[stat]:
            if row[1] == NA:
                c += '<td><span class="na-t">不适用</span></td>'
                continue
            if u:
                c += f'<td>{row[1][i]}</td>'
            for cur in row[2]:
                v = row[2][cur][i]
                c += '<td><span class="na-t">—</span></td>' if v is None else f'<td>{money(v)}</td>'
        if OPS_M[i] == '2026-12' and not x.closed:
            return c + '<td class="conv"><span class="na-t">—</span></td>'
        v = conv(stat, i)
        c += (f'<td class="conv"><span class="na-t">缺少 {"、".join(v[1])} 汇率</span></td>' if isinstance(v, tuple) else f'<td class="conv">{usd(v)}</td>')
        return c
    rows = _rows_frame(ncol, body, x, split=x is SPLIT and stat == "销售", amounts=True)
    return (f'<div class="tbl-wrap" tabindex="0" role="region" aria-label="{stat} 完整月度统计表"><table class="mtable"><thead>{h1}{h2}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')

def cust_table(x):
    h1 = '<tr><th rowspan="2" class="stick">月份</th><th rowspan="2">统计截至日</th><th rowspan="2">结果类型</th>' + ''.join(f'<th colspan="{len(v)}" class="grp">{k} · 家</th>' for k, v in CUST.items()) + '</tr>'
    h2 = '<tr>' + ''.join(f'<th>{t}</th>' for v in CUST.values() for t, _ in v) + '</tr>'
    ncol = 1 + sum(len(v) for v in CUST.values())
    rows = _rows_frame(ncol, lambda i: ''.join(f'<td>{vs[i]}</td>' for v in CUST.values() for _, vs in v), x)
    return (f'<div class="tbl-wrap" tabindex="0" role="region" aria-label="客户数与供应商数完整月度统计表"><table class="mtable"><thead>{h1}{h2}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')

def rate_table(x):
    cs = ['CNY', 'NGN']
    h1 = '<tr><th rowspan="2" class="stick">月份</th><th rowspan="2">统计截至日</th><th rowspan="2">结果类型</th>' + ''.join(f'<th colspan="2" class="grp">{c} → USD</th>' for c in cs) + '</tr>'
    h2 = '<tr>' + '<th>汇率</th><th>汇率日期</th>' * len(cs) + '</tr>'
    rows = []
    for i in reversed(range(len(OPS_M))):
        m = OPS_M[i]
        if m == '2026-12' and not x.closed:
            continue
        if i == OPS_GAP:
            rows.append(f'<tr class="gap mstart"><th class="stick">{m}</th><td colspan="{2 * len(cs) + 2}">无数据</td></tr>')
            continue
        c = ''
        for cur in cs:
            r = RATES[m].get(cur)
            c += '<td colspan="2" class="l"><span class="na-t">缺少汇率</span></td>' if r is None else f'<td>{r[0]}</td><td class="t-gen">{r[1]}</td>'
        rows.append(f'<tr class="mstart"><th class="stick">{m}</th><td>{month_end(m)}</td><td>整月</td>{c}</tr>')
    return (f'<div class="tbl-wrap" tabindex="0" role="region" aria-label="折算 USD 所用汇率"><table class="mtable rates"><thead>{h1}{h2}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')

def ops_detail_body(funder, x):
    blocks = []
    if funder:
        for g, items in OPS_GROUPS:
            blocks.append(f'<h2 class="dgrp">{g}</h2>')
            for st in items:
                dates = '<span>12 月主合同截至 2026-12-27，外销订单截至 2026-12-28</span>' if x is SPLIT and st == '销售' else ''
                blocks.append(f'<div class="panel tbl-panel"><div class="tbl-h"><h3>{st}</h3>{dates}</div>{stat_table(st, x)}</div>')
    blocks.append('<h2 class="dgrp">往来方</h2>' if funder else '')
    blocks.append('<div class="panel tbl-panel"><div class="tbl-h"><h3>客户数与供应商数</h3></div>'
                  + cust_table(x) + '</div>')
    if funder:
        blocks.append('<h2 class="dgrp">折算依据</h2><div class="panel tbl-panel"><div class="tbl-h"><h3>月末汇率</h3>'
                      f'<span>{RATE_SRC}</span></div>'
                      + rate_table(x) + '</div>')
    return ''.join(blocks)

def detail_page(kind, funder, back, top='', note='', x=DAILY):
    name = '企业丁（演示）' if x.key == 'd' else '企业甲（演示）'
    if kind == 'fin':
        title = '企业融资月度统计 · 全部明细'
        meta = f'<span>UTC · {x.period}</span>'
        table = fin_table(funder, x)
        action = financing_retry(x, funder, detail=True)
        crumb = '融资统计全部明细'
    else:
        title = '企业经营月度统计 · 全部明细'
        meta = f'<span>直接交易方</span><span>{ops_meta(x, pending=False)}</span>'
        table = None
        action = ''
        if funder:
            meta += '<span>2026-07 无数据，期间未合计</span>'
        crumb = '经营统计全部明细'
    lockbar = ''
    if not funder:
        lockbar = (f'<div class="lock-bar">{ic("i-lock", "ic lk")}<b>权限不足</b>'
                   f'<a class="pill solid" href="{note or "#/issuer-connect"}">{"查看当前身份" if note else "连接钱包"}</a></div>')
    path = [('代币', 'tokens'), ('示例应收代币 A', 'token-funder')] if x.key == 'd' else [('发行企业', 'issuers')]
    if x is OTHER and not funder:
        path = []
    body = (f'<div class="page-head"><div><h1>{title}</h1><p class="d-meta">{meta}</p></div>{action}</div>'
            + lockbar + (f'<div class="panel tbl-panel">{table}</div>' if table is not None
                         else f'<div class="dstack">{ops_detail_body(funder, x)}</div>'))
    return top + f'<div class="wrap page">{crumbs(*path, (name, back), (crumb, ""))}{body}</div>'

for x, label in STAGES + [(OTHER, '企业丁 · 实际融资企业')]:
    back = 'issuer-nonissuer-funder' if x is OTHER else 'issuer-' + x.key
    for key, group in [('fin','企业融资月度统计 · 全部明细'), ('ops','企业经营月度统计 · 全部明细')]:
        if x is OTHER and key == 'ops':
            continue
        if x is not OTHER:
            S.append(screen(key + '-detail-' + x.key + '-public', group,
                            label + ' · 资格变化',
                            detail_page(key, False, back + '-public', x=x), connect='issuer-connect'))
        S.append(screen(key + '-detail-' + x.key, group, label, detail_page(key, True, back, x=x),
                        wallet=WALLET, wallet_panel='issuer-wallet'))

S.append(screen('fin-detail-d-public', '企业融资月度统计 · 全部明细', '企业丁 · 资格变化后仅公开计数',
                detail_page('fin', False, 'issuer-nonissuer', x=OTHER), connect='issuer-connect'))

S.append(screen('fin-detail', '企业融资月度统计 · 全部明细', '已连接 · 可查看全部', detail_page('fin', True, 'issuer-funder'),
                wallet=WALLET, wallet_panel='issuer-wallet'))
S.append(screen('fin-detail-public', '企业融资月度统计 · 全部明细', '公众 · 只含公开计数', detail_page('fin', False, 'issuer'), connect='issuer-connect'))
S.append(screen('fin-detail-revert', '企业融资月度统计 · 全部明细', '阅读中暂时无法确认可查看的内容 · 受限项停止展示',
                detail_page('fin', False, 'issuer-revert', top=f'<div class="wrap revert-wrap">{revert}</div>', note='#/issuer-wallet-stale'),
                wallet=WALLET, wallet_panel='issuer-wallet-stale'))
S.append(screen('ops-detail', '企业经营月度统计 · 全部明细', '已连接 · 可查看全部', detail_page('ops', True, 'issuer-funder'),
                wallet=WALLET, wallet_panel='issuer-wallet'))
S.append(screen('ops-detail-public', '企业经营月度统计 · 全部明细', '公众 · 只含客户数与供应商数', detail_page('ops', False, 'issuer'), connect='issuer-connect'))
for funder in (True, False):
    sid = 'detail-fail' if funder else 'detail-fail-public'
    attrs = dict(wallet=WALLET, wallet_panel='issuer-wallet') if funder else dict(connect='issuer-connect')
    S.append(screen(sid, '企业经营月度统计 · 全部明细', '明细读取失败',
                    f'<div class="wrap page">{crumbs(("发行企业", "issuers"), ("企业甲（演示）", "issuer"), ("经营统计全部明细", ""))}'
                    '<div class="page-head"><div><h1>企业经营月度统计 · 全部明细</h1></div></div>'
                    + retry_box('ops-detail', 'issuer') + '</div>', **attrs))

# ======================= 从企业页连接钱包、当前钱包（复制公共框架画面） =======================
FRAME = (SHARED / '公共框架.html').read_text(encoding='utf-8')
LOGIN = ('connect', 'connect-wallet', 'connect-verify', 'connect-ok', 'connect-cancel',
         'connect-refused', 'connect-fail', 'connect-locked', 'connect-launch', 'sign-fail')
PANELS = ('wallet', 'wallet-stale')
LINKS = {'home': 'issuer', 'home-funder': 'issuer-funder', 'home-revert': 'issuer-revert'}
LINKS.update({name: 'issuer-' + name for name in LOGIN + PANELS})

def clone(src, group):
    m = re.search(r'(<div class="screen" data-screen="%s"[^>]*>)(.*?)</div><!--/screen-->' % re.escape(src), FRAME, re.S)
    tag, body = m.group(1), m.group(2)
    tag = re.sub(r'data-(screen|bg|close|wallet-panel|connect)="([^"]+)"', lambda x: f'data-{x.group(1)}="{LINKS.get(x.group(2), x.group(2))}"', tag)
    tag = tag.replace('data-nav="home"', 'data-nav="issuers"')
    tag = re.sub(r'data-group="[^"]*"', f'data-group="{group}"', tag)
    body = re.sub(r'href="#/([^"]+)"', lambda x: f'href="#/{LINKS.get(x.group(1), x.group(1))}"', body)
    return tag + body + '</div><!--/screen-->'

for s in LOGIN:
    S.append(clone(s, '企业页 · 连接钱包'))
for s in PANELS:
    S.append(clone(s, '企业页 · 当前钱包'))

OUT.write_text('\n'.join(S) + '\n', encoding='utf-8')
print(f'{OUT.name}：{sum(x.count(chr(60) + "div class=" + chr(34) + "screen" + chr(34)) for x in S)} 屏')
