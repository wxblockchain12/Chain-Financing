"""首页（WS-758）页面生成器：写出 P1-首页/src/画面.html 与 parts/ 下的主视觉、代币区片段，由 _shared/build.py 拼装为 P1-首页/首页.html。

源文字为中文；英文界面由 _shared/build.py 按 _shared/译文.json 与本目录 译文.json 生成（默认英文，地址前缀 zh/ 为中文）。
依据 首页 v2.14（DISC-09）、公共规则 v2.15（DISC-05、DISC-08）。页面数据均为演示数据。
首页内容对公众与资金方相同：没有融资统计、页面内连接钱包按钮、权限说明与排序说明（PRD 首页 1.2 设计约束）。

画面（data-screen）：
  home / home-funder / home-limited / home-revert       公众；已连接的资金方、未获得阅读范围、暂时无法确认可查看的内容（首页内容相同，页头钱包面板不同）
  其余首页画面保留所选身份，含空、不完整、分批旧值、部分恢复、单月和概要异常、读取失败
发行企业卡与企业列表共用同一片段，缺月示例单独取自 parts/issuer-cards-gap.html。
"""
import pathlib
import re

SRC = pathlib.Path(__file__).resolve().parent
PARTS = SRC / 'parts'
TZ8 = '（UTC+08:00）'
STAT_AT, TOKEN_AT, ISSUER_AT = '2026-12-10 10:00', '2026-12-10 09:00', '2026-12-10 08:00'
ADDR = '0x8A…3F21'
NET_A, NET_B = '示例 EVM 网络', '示例网络 B'

# 首页代币：当前有效、未全部销毁，按成功铸造时间由近到远，最多 6 枚（与 P3 代币列表的演示代币一致）
# (后缀, 原发行企业, 网络, 未销毁数量, 代币价值 USD（未销毁数量 × 当前有效单位价值，最多 6 位小数）, 销毁情况, 代币标准, 资产槽位, 链上代币 ID, 成功铸造时间)
# 主视觉数量卡展示第一枚代币的成功铸造数量（全部发行数量，含已销毁部分）；F 未发生销毁，与代币详情一致
TOKENS = [
    ('F', '企业丙（演示）', NET_A, '1,200,000.000000', '1,200,000.00', '未销毁', 'ERC-3525', 'C', '301', '2026-12-02 10:15'),
    ('E', '企业乙（演示）', NET_A, '450,000.000000', '450,000.00', '未销毁', 'ERC-3525', 'B', '202', '2026-11-18 16:40'),
    ('D', '企业甲（演示）', NET_A, '300,000.000000', '300,000.00', '未销毁', 'ERC-3525', 'A', '103', '2026-10-21 09:30'),
    ('A', '企业甲（演示）', NET_A, '800,000.000001', '800,000.000001', '部分销毁', 'ERC-3525', 'A', '101', '2026-09-15 14:20'),
    ('C', '企业乙（演示）', NET_B, '650,000.000000', '650,000.00', '部分销毁', 'ERC-1155', None, '7', '2026-08-21 16:40'),
    ('K', '企业乙（演示）', NET_A, '380,000.000000', '380,000.00', '未销毁', 'ERC-3525', 'B', '204', '2026-07-12 11:05'),
]
CHAIN_ID = '31337'
MINTED_F = '1,200,000.000000'


def ic(name):
    return f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><use href="#{name}"/></svg>'


LOCK, ALERT, FILE = ic('i-lock'), ic('i-alert'), ic('i-file')
PART = '<span class="flag part">不完整</span>'


def last_read(at):
    """仅用于沿用的演示旧值。时区随时间显示，月份在图下逐项指明。"""
    if not at:
        return ''
    iso = at.replace(' ', 'T') + '+08:00'
    return (f'<div class="last-read"><span class="flag stale">未更新</span>'
            f'<span class="retrieved">上次成功取得</span>'
            f'<time datetime="{iso}">{at}{TZ8}</time></div>')


# 平台统计与第一枚代币的概要相互独立，只有沿用旧值的项带时间。
def hnode(cls, label, val, unit, sub='', flag='', amt=False, at=''):
    extra = f'<span class="hn-sub">{sub}</span>' if sub else ''
    b = '<b class="amt">' if amt else '<b>'
    result = (f'{b}{val}<small>{unit}</small></b>{extra}{last_read(at)}'
              if val is not None else '<span class="na">暂时无法取得</span>')
    return (f'<div class="hnode {cls}"><svg class="hn-coin" viewBox="0 0 200 200" aria-hidden="true"><use href="#coin"/></svg>'
            f'<div class="hn-t"><span class="hn-l">{label}{flag}</span>{result}</div></div>')


def hero(chips=True, iss='3', tok='12', val='9,850,000.000001', val_sub='', val_flag='',
         value_at='', minted=MINTED_F, minted_at='', retry=''):
    t = TOKENS[0]
    stats = (hnode('n1', '发行企业数', iss, '家')
             + hnode('n2', '代币数', tok, '笔')
             + hnode('n3', '累计发行价值', val, 'USD', val_sub, val_flag, amt=True, at=value_at))
    if retry:
        stats += f'<a class="link stat-retry" data-retry href="#/{retry}">重新读取</a>'
    token = to_chip = links = ''
    if chips:
        token = f'<span class="hnet" role="img" aria-label="网络 · {t[2]}" title="{t[2]}"><svg viewBox="0 0 24 24" aria-hidden="true"><use href="#net"/></svg></span>'
        links = '<line x1="50" y1="9" x2="50" y2="48"/><line x1="50" y1="9" x2="14" y2="22"/><line x1="50" y1="9" x2="86" y2="24"/>'
        if minted is not None:
            token += (f'<div class="chip c1"><span class="hn-l">成功铸造数量</span>'
                      f'<b>{minted} <small>DEMO-{t[0]}</small></b>{last_read(minted_at)}</div>')
            to_chip = '<line x1="50" y1="48" x2="84" y2="86"/>'
    return f'''<section class="hero" aria-label="信息披露">
  <div class="wrap">
    <div>
      <span class="eyebrow"><i></i>INFORMATION DISCLOSURE</span>
      <h1 data-en="Every &lt;em&gt;token&lt;/em&gt;,&lt;br&gt;traceable to &lt;em&gt;real assets&lt;/em&gt;">每一枚<em>代币</em>，<br>都能追溯到<em>真实资产</em></h1>
      <p class="lead">查阅代币发行与销毁记录，追溯发行文件、底层资产及融资项目。</p>
      <div class="hero-actions">
        <a class="pill solid lg" href="#/issuers">查看发行企业</a>
        <a class="pill lg" href="#/tokens">浏览代币</a>
      </div>
    </div>
    <div class="hero-visual hnet-v" role="group" aria-label="平台统计">
      <svg class="hero-orbits" aria-hidden="true" viewBox="0 0 1040 700"><use href="#orbits"/></svg>
      <svg class="hn-links" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {links}<line x1="50" y1="48" x2="14" y2="22"/><line x1="50" y1="48" x2="86" y2="24"/><line x1="50" y1="48" x2="19" y2="81"/>{to_chip}
      </svg>
      <svg class="coin-main" viewBox="0 0 264 264" aria-hidden="true"><use href="#hero-coin"/></svg>
      <div class="ground" aria-hidden="true"></div>
      {token}{stats}
    </div>
  </div>
</section>
'''


# ---------------- 代币区：最多 6 枚，代币列表字段 + 代币符号与标准、资产槽位与链上代币 ID、成功铸造时间 ----------------
def tcard(t, value_at=''):
    s, iss, net, qty, val, burn, std, slot, tid, minted = t
    detail = "token" if s == "A" else "token-" + s.lower()
    issuer = {'企业甲（演示）': 'issuer', '企业乙（演示）': 'issuer-b', '企业丙（演示）': 'issuer-c'}[iss]
    slot_row = (f'<div><span>资产槽位 · 链上代币 ID</span><b>{slot} · {tid}</b></div>' if slot
                else f'<div><span>链上代币 ID</span><b>{tid}</b></div>')
    burn_cls = 'info' if burn == '部分销毁' else 'neutral'
    # 整卡进入代币详情（DISC-09-F03），原发行企业名称单独进入企业页，叠在整卡链接之上（与代币列表卡片相同）
    return f'''<article class="tcard">
  <a class="tc-cover" href="#/{detail}" aria-label="查看 示例应收代币 {s} 详情"></a>
  <div class="t-top">
    <span class="t-ico" aria-hidden="true"><svg class="t-icon" viewBox="0 0 200 200"><use href="#coin"/></svg></span>
    <div class="t-id"><span class="t-name">示例应收代币 {s}</span><a class="t-iss" href="#/{issuer}">{iss}</a></div>
    <span class="t-net"><svg class="net-i" viewBox="0 0 24 24" aria-hidden="true"><use href="#net"/></svg>{net}</span>
  </div>
  <div class="t-metrics">
    <div><span>未销毁数量</span><b>{qty}<small>DEMO-{s}</small></b></div>
    <div><span>代币价值</span><b>{val}<small>USD</small></b>{last_read(value_at)}</div>
  </div>
  <div class="t-rows">
    <div><span>代币符号 · 代币标准</span><b>DEMO-{s} · {std}</b></div>
    {slot_row}
    <div><span>成功铸造时间</span><b>{minted}{TZ8}</b></div>
  </div>
  <div class="t-tags"><span class="tag ok">有效</span><span class="tag {burn_cls}">{burn}</span></div>
</article>'''


def tokens_sec(stale=False):
    cards = []
    for t in TOKENS:
        if stale and t[0] == 'F':
            # 仅代币 F 的估值沿用旧结果，数量、成功铸造时间均未受影响。
            old = (*t[:4], '1,140,000.00', *t[5:])
            cards.append(tcard(old, TOKEN_AT))
        else:
            cards.append(tcard(t))
    head = ('<div class="sec-head"><div><span class="idx">02 · TOKENS</span><h2>代币</h2></div>'
            '<a class="link" href="#/tokens">查看全部代币 →</a></div>')
    return (f'<section class="block home-tokens"><div class="wrap">\n{head}\n<div class="tokens whole">'
            + ''.join(cards) + '</div>\n</div></section>\n')


def state_sec(idx, title, box, link=''):
    return (f'<section class="block home-tokens"><div class="wrap">\n<div class="sec-head"><div><span class="idx">{idx}</span>'
            f'<h2>{title}</h2></div>{link}</div>\n{box}\n</div></section>')


def screen(sid, title, body, attrs=''):
    return f'<div class="screen" data-screen="{sid}" data-nav="home" data-group="首页" data-title="{title}"{attrs}>\n{body}\n</div><!--/screen-->\n'


ISSUERS = '<!--@include parts/home-issuers.html-->'
TOKENS_INC = '<!--@include parts/home-tokens.html-->'
TRACE = '<!--@include parts/home-trace-a.html-->\n<!--@include parts/home-trace-z.html-->'
W = f' data-wallet="{ADDR}"'
# 首页发行企业展示数量 N = 6（H-08，设计决定）：按企业最近一次成功铸造时间由近到远取前 6 家（3 列 × 2 行，与代币区最多 6 枚一致），
# 不足 6 家全部展示；其余经“全部企业 →”在发行企业列表阅读。演示只有 3 家，不新增样本。
ISSUER_HEAD = ('<section class="block"><div class="wrap">\n<div class="sec-head"><div><span class="idx">01 · ISSUERS</span><h2>发行企业</h2></div>'
               '<a class="link" href="#/issuers">全部企业 →</a></div>\n')


def issuer_section(cards):
    return ISSUER_HEAD + f'<div class="issuers whole">{cards}</div>\n</div></section>\n'


# 默认卡由首页和企业列表共用。示例仅替换相关区块，沿用企业、注册地、发行笔数和跳转。
CARDS = (SRC.parents[1] / '_shared/parts/issuer-cards.html').read_text(encoding='utf-8')


def section_in(card, start, end, value):
    a = card.index(f'<div class="{start}"')
    b = card.index(f'<div class="{end}"', a)
    return card[:a] + value + '\n  ' + card[b:]


def counts(card, projects, requests, note=''):
    for label, value in [('已成立项目数', projects), ('已发布需求数', requests)]:
        number = f'<b>{value}</b>' if value is not None else '<b class="ec-missing">不完整</b>'
        card, n = re.subn(r'<b>\d+</b>(?=<span>' + label + '</span>)', number, card)
        if n != 1:
            raise ValueError(f'共用企业卡缺少唯一的{label}')
    if note:
        # 提示与计数共用一行网格，正常卡不留空行。
        start = card.index('<div class="ec-nums">')
        end = card.index('<div class="ec-foot">', start)
        group = f'<div>{card[start:end]}<div class="ec-count-note">{note}</div></div>'
        return card[:start] + group + '\n  ' + card[end:]
    return card


def chart(card, months, values, total, note='', old=(), unread=()):
    # 各画面预置业务结果，按同一比例绘制示例柱图。空缺和确认零笔使用不同标识。
    if len(months) != 6 or len(values) != 6:
        raise ValueError('成功融资示例必须保留六个月份位置')
    if total is not None and (None in values or old or total != sum(values)):
        raise ValueError('只可合计六个均已确认且已更新的月份')
    bars = []
    for month, val in zip(months, values):
        if month in unread:
            if val is not None:
                raise ValueError('未读到的月份不能带数值')
            bars.append(f'<div class="ec-unread"><em>—</em><span>{month[-2:]}</span></div>')
            continue
        if val is None:
            bars.append(f'<div><i class="gap"></i><span>{month[-2:]}</span></div>')
            continue
        mark = ' class="old-month"' if month in old else ''
        bar = f'<i class="on" style="height:{val * 12}px"></i>' if val else '<i style="height:4px"></i>'
        bars.append(f'<div{mark} title="{month} 成功融资 {val} 笔"><em>{val}</em>{bar}<span>{month[-2:]}</span></div>')
    result = ('<span class="ec-gap">不完整</span>' if total is None
              else f'<b class="ec-v">{total}<small>笔</small></b>')
    plot = (f'<div class="ec-fin" aria-label="{months[0]} 至 {months[-1]}（UTC）每月成功融资笔数">'
            f'<div class="ec-fin-h"><span class="ec-l">近 6 月成功融资</span>{result}</div>'
            f'<div class="ec-plot"><div class="ec-fin-c">{"".join(bars)}</div>'
            f'<span class="ec-months">{months[0]} – {months[-1]} UTC</span></div>{note}</div>')
    return section_in(card, 'ec-fin', 'ec-nums', plot)


DEC = ('2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11')
JAN = (*DEC[1:], '2026-12')


def sample_cards():
    cards = CARDS.split('</article>')
    if len(cards) != 4:
        raise ValueError('请核对首页三家演示企业及其跨月样本')
    for card, name in zip(cards, '丙甲乙'):
        if f'企业{name}（演示）' not in card:
            raise ValueError('共用卡片顺序已变，请同步首页样本')
    return cards


def issuer_months(*batches):
    """A20：只标出旧值对应的月份，不能与新值相加。"""
    cards = sample_cards()
    old = [m for months, _ in batches for m in months]
    through = {'2026-10': '2026-10-31', '2026-11': '2026-11-30'}
    notes = ''.join('<div><span>整月</span> · <span>统计截至日</span> '
                    + ' / '.join(through[m] for m in months) + ' UTC' + last_read(at) + '</div>'
                    for months, at in batches)
    cards[0] = chart(cards[0], DEC, (0, 0, 0, 0, 1, 0), None, f'<div class="month-notes">{notes}</div>', old)
    return issuer_section('</article>'.join(cards))


def gap_cards():
    cards = sample_cards()
    cards[0] = chart(cards[0], DEC, (0, 0, None, 0, 1, 0), None, '<div class="ec-reason">2026-08 来源无该月数据</div>')
    cards[0] = counts(cards[0], None, 2, '<div class="ec-reason">已成立项目数缺 2026-08</div>')
    return '</article>'.join(cards)


def daily_cards(projects, *, failed=False, recovered=False):
    """A17、A19 使用独立验收样本。甲的需求数不变，只有沿用旧值时提示取得时间。"""
    cards = sample_cards()
    a = cards[1]
    note = ''
    if failed:
        note = '<span>已发布需求数</span>' + last_read('2026-12-29 10:00')
    if failed or recovered:
        a = chart(a, DEC, (1, 2, 0, 1, 2, None), None, unread=('2026-11',))
        target = 'home-request-restored' if failed else 'home-dec29'
        footer = '<div class="ec-foot">'
        a = a.replace(footer, footer + f'<a class="ec-retry" data-retry href="#/{target}">重新读取</a>')
    else:
        a = chart(a, DEC, (1, 2, 0, 1, 2, 3), 9)
    cards[1] = counts(a, projects, 23, note)
    return issuer_section('</article>'.join(cards))


def january_cards(december, total, *, new_month=False, correction=False):
    """1 月 1 日只确认上月；1 月 2 日新月首日计入项目和需求，不进入六个月柱图。"""
    cards = sample_cards()
    note = ''
    if december is None:
        note = ('<div class="ec-reason"><span>2026-12 待确认整月</span>'
                '<div><span>月内</span> · <span>统计截至日</span> 2026-12-30 UTC</div></div>')
    elif correction:
        note = ('<div class="ec-reason"><span>2026-12</span> · <span>已更正</span> '
                '<span>2027-01-02 11:00（UTC）</span></div>')
    # 丙、甲、乙均切换至同一 UTC 窗口；仅甲的 12 月融资按场景变化。
    cards[0] = chart(cards[0], JAN, (0, 0, 0, 1, 0, 0), 1)
    a = chart(cards[1], JAN, (2, 0, 1, 2, 3, december), total, note)
    cards[1] = counts(a, 14 if new_month else 13, 24 if new_month else 23)
    cards[2] = chart(cards[2], JAN, (1, 1, 0, 0, 1, 0), 3)
    return issuer_section('</article>'.join(cards))


(PARTS / 'issuer-cards-gap.html').write_text(gap_cards(), encoding='utf-8')
(PARTS / 'home-hero.html').write_text(hero(), encoding='utf-8')
(PARTS / 'home-tokens.html').write_text(tokens_sec(), encoding='utf-8')
(PARTS / 'home-tokens-stale.html').write_text(tokens_sec(stale=True), encoding='utf-8')
for suffix in ('', '-gap'):
    cards = f'<!--@include parts/issuer-cards{suffix}.html-->'
    (PARTS / f'home-issuers{suffix}.html').write_text(issuer_section(cards), encoding='utf-8')


out = ['<!-- 首页（DISC-09）：主视觉（区块链网络构图 + 平台统计）、发行企业展示、代币展示、追溯说明。由 生成.py 写出，勿手改。 -->\n']
HERO = '<!--@include parts/home-hero.html-->'
BODY = HERO + ISSUERS + TOKENS_INC + TRACE
out.append(screen('home', '未登录 · 默认或主动退出后', BODY))
# 已连接：首页内容与公众相同，只有页头显示钱包地址、钱包面板不同
out.append(screen('home-funder', '已连接 · 资金方（首页内容与公众相同）', BODY, W + ' data-wallet-panel="wallet"'))
out.append(screen('home-limited', '已连接 · 未获得阅读范围（首页内容不变）', BODY, W + ' data-wallet-panel="wallet-nomatch"'))
out.append(screen('home-revert', '已连接 · 暂时无法确认可查看的内容（首页内容不变）', BODY, W + ' data-wallet-panel="wallet-stale"'))

# 以下各屏是可独立选择的静态结果，不执行统计或时钟逻辑。
for sid, title, cards in [
    ('home-dec28', '月内累计 · 截至 12 月 28 日', daily_cards(12)),
    ('home-dec29', '月内累计 · 截至 12 月 29 日', daily_cards(13)),
    ('home-cutoffs', '不同截至日 · 需求未更新、11 月读取失败', daily_cards(13, failed=True)),
    ('home-request-restored', '部分恢复 · 仅需求更新至 29 日', daily_cards(13, recovered=True)),
    ('home-dec-pending', '跨月 · 12 月融资待确认整月', january_cards(None, None)),
    ('home-dec-full', '跨月 · 12 月整月已补齐', january_cards(3, 11)),
    ('home-jan01', '新月 · 已收到 1 月 1 日累计', january_cards(3, 11, new_month=True)),
    ('home-dec-corrected', '历史更正 · 12 月融资改为 2 笔', january_cards(2, 10, new_month=True, correction=True)),
]:
    out.append(screen(sid, '验收样本 · ' + title, HERO + cards + TOKENS_INC + TRACE))

# 空：没有发行企业和代币；主视觉不放代币卡片
empty_i = state_sec('01 · ISSUERS', '发行企业', f'<div class="state-box empty">{FILE}<div><b>当前没有可展示的发行企业</b></div></div>')
empty_t = state_sec('02 · TOKENS', '代币', f'<div class="state-box empty">{FILE}<b>当前没有可展示的代币</b></div>',
                    '<a class="link" href="#/tokens">查看全部代币 →</a>')
out.append(screen('home-empty', '空 · 尚无发行企业与代币', hero(chips=False, iss='0', tok='0', val='0') + empty_i + empty_t + TRACE))

# 不完整：一枚代币缺初始单位价值；发行企业卡上企业丙 2026-08 无数据（卡片字段按发行企业列表定义）
out.append(screen('home-partial', '数据不完整 · 缺初始单位价值与企业缺月',
                  hero(val='9,350,000.000001', val_sub='已知小计（11 / 12 笔）', val_flag=PART) + '<!--@include parts/home-issuers-gap.html-->' + TOKENS_INC + TRACE))

# DISC-09-A20：三个独立结果 → 仅代币恢复 → 全部恢复（回到当前身份的默认首页）。
mixed = hero(value_at=STAT_AT) + issuer_months((['2026-10'], ISSUER_AT))
out.append(screen('home-stale', '不同批次 · 统计、代币价值、企业融资未更新',
                  mixed + '<!--@include parts/home-tokens-stale.html-->' + TRACE))
out.append(screen('home-recovered', '部分恢复 · 仅代币价值已更新', mixed + TOKENS_INC + TRACE))
out.append(screen('home-months-same', '企业融资 · 两个月同批未更新',
                  HERO + issuer_months((['2026-10', '2026-11'], ISSUER_AT)) + TOKENS_INC + TRACE))
out.append(screen('home-months-split', '企业融资 · 两个月分批未更新',
                  HERO + issuer_months((['2026-10'], ISSUER_AT), (['2026-11'], '2026-12-10 07:00')) + TOKENS_INC + TRACE))

# DISC-09-A21：概要中的数量和网络独立展示。
out.append(screen('home-mint-stale', '代币概要 · 成功铸造数量未更新',
                  hero(minted_at=TOKEN_AT) + ISSUERS + TOKENS_INC + TRACE))
out.append(screen('home-mint-missing', '代币概要 · 数量无旧值，仅展示网络',
                  hero(minted=None) + ISSUERS + TOKENS_INC + TRACE))

# 无旧值时不填零、不标时间。代币展示整体失败时不显示概要。
out.append(screen('home-stat-fail', '无旧值 · 累计发行价值暂时无法取得',
                  hero(val=None, retry='home') + ISSUERS + TOKENS_INC + TRACE))
# 各组重读只补回该组。S 平台统计，I 发行企业，T 代币展示（含概要）。
failures = {
    '': ('home', ''),
    'T': ('home-fail', '代币展示'),
    'I': ('home-issuers-fail', '发行企业'),
    'S': ('home-stats-fail', '平台统计'),
    'IT': ('home-lists-fail', '发行企业、代币展示'),
    'ST': ('home-stats-tokens-fail', '平台统计、代币展示'),
    'SI': ('home-stats-issuers-fail', '平台统计、发行企业'),
    'SIT': ('home-fail-all', '全部'),
}
for missing, (sid, title) in failures.items():
    if not missing:
        continue
    targets = {group: failures[missing.replace(group, '')][0] for group in missing}
    stats = dict(iss=None, tok=None, val=None, retry=targets['S']) if 'S' in missing else {}
    top = hero(chips='T' not in missing, **stats)
    issuers = ISSUERS
    tokens = TOKENS_INC
    if 'I' in missing:
        issuers = state_sec('01 · ISSUERS', '发行企业',
                            f'<a class="pill" data-retry href="#/{targets["I"]}">重新读取</a>',
                            '<a class="link" href="#/issuers">全部企业 →</a>')
    if 'T' in missing:
        tokens = state_sec('02 · TOKENS', '代币', f'<div class="state-box">{ALERT}<b>代币暂时无法取得</b>'
                           f'<div class="acts"><a class="pill solid" data-retry href="#/{targets["T"]}">重新读取</a></div></div>',
                           '<a class="link" href="#/tokens">查看全部代币 →</a>')
    out.append(screen(sid, f'无旧值 · {title}暂时无法取得', top + issuers + tokens + TRACE))

(SRC / '画面.html').write_text(''.join(out), encoding='utf-8')
