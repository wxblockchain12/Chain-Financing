"""首页（WS-758）页面生成器：写出 P1-首页/src/画面.html 与 parts/ 下的主视觉、代币区片段，由 _shared/build.py 拼装为 P1-首页/首页.html。

源文字为中文；英文界面由 _shared/build.py 按 _shared/译文.json 与本目录 译文.json 生成（默认英文，地址前缀 zh/ 为中文）。
依据 首页 v2.11（DISC-09）、公共规则 v2.12（DISC-05、DISC-08）。页面数据均为演示数据。
首页内容对公众与资金方相同：没有融资统计、页面内连接钱包按钮、权限说明与排序说明（PRD 首页 1.2 设计约束）。

画面（data-screen）：
  home / home-funder / home-limited / home-revert       公众；已连接的资金方、未获得阅读范围、暂时无法确认可查看的内容（首页内容相同，页头钱包面板不同）
  其余首页画面保留所选身份，含空、不完整、分批旧值、部分恢复、单月和概要异常、读取失败
发行企业卡与企业列表共用同一片段，缺月示例单独取自 parts/issuer-cards-gap.html。
"""
import pathlib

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


def last_read(at, scope=''):
    """仅用于沿用的演示旧值。时区随时间显示，月份在图下逐项指明。"""
    if not at:
        return ''
    label = f'<strong>{scope}</strong>' if scope else ''
    iso = at.replace(' ', 'T') + '+08:00'
    return (f'<div class="last-read">{label}<span class="flag stale">未更新</span>'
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
         value_at='', minted=MINTED_F, minted_at=''):
    t = TOKENS[0]
    stats = (hnode('n1', '发行企业数', iss, '家')
             + hnode('n2', '代币数', tok, '笔', '含已失效、已全部销毁')
             + hnode('n3', '累计发行价值', val, 'USD', val_sub, val_flag, amt=True, at=value_at))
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
      <p class="lead">先看哪些企业发行了代币，再查阅每枚代币的发行、链上身份、有效性与销毁情况，并追溯发行文件、底层资产与融资项目。</p>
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
      <div class="stats-note">数据定时同步，非实时</div>
    </div>
  </div>
</section>
'''


# ---------------- 代币区：最多 6 枚，代币列表字段 + 代币符号与标准、资产槽位与链上代币 ID、成功铸造时间 ----------------
def tcard(t, value_at=''):
    s, iss, net, qty, val, burn, std, slot, tid, minted = t
    slot_row = (f'<div><span>资产槽位 · 链上代币 ID</span><b>{slot} · {tid}</b></div>' if slot
                else f'<div><span>链上代币 ID</span><b>{tid}</b></div>')
    burn_cls = 'info' if burn == '部分销毁' else 'neutral'
    # 整卡进入代币详情（DISC-09-F03），原发行企业名称单独进入企业页，叠在整卡链接之上（与代币列表卡片相同）
    return f'''<article class="tcard">
  <a class="tc-cover" href="#/token" aria-label="查看 示例应收代币 {s} 详情"></a>
  <div class="t-top">
    <span class="t-ico" aria-hidden="true"><svg class="t-icon" viewBox="0 0 200 200"><use href="#coin"/></svg></span>
    <div class="t-id"><span class="t-name">示例应收代币 {s}</span><a class="t-iss" href="#/issuer">{iss}</a></div>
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


def issuer_months(*batches):
    """只给首页企业丙的融资图加月份说明，不改企业列表共用卡。"""
    cards = (SRC.parents[1] / '_shared/parts/issuer-cards.html').read_text(encoding='utf-8')
    first, rest = cards.split('</article>', 1)
    if '企业丙（演示）' not in first:
        raise ValueError('首页融资旧值示例需要企业丙卡片')
    notes = []
    for months, at in batches:
        for month in months:
            anchor = f'<div title="{month} 成功融资'
            if first.count(anchor) != 1:
                raise ValueError(f'企业丙融资图缺少唯一的 {month}')
            first = first.replace(anchor, anchor.replace('<div ', '<div class="old-month" '))
        notes.append(last_read(at, ' / '.join(months)))
    end = first.rindex('</div>', 0, first.index('<div class="ec-nums">'))
    group = '<div class="month-notes">' + ''.join(notes) + '</div>'
    return issuer_section(first[:end] + group + first[end:] + '</article>' + rest)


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

# 空：没有发行企业和代币；主视觉不放代币卡片
empty_i = state_sec('01 · ISSUERS', '发行企业', f'<div class="state-box empty">{FILE}<div><b>当前没有可展示的发行企业</b></div></div>')
empty_t = state_sec('02 · TOKENS', '代币', f'<div class="state-box empty">{FILE}<div><b>当前没有可展示的代币</b><p>可在代币列表中查看全部代币。</p></div>'
                    '<div class="acts"><a class="pill" href="#/tokens">进入代币列表</a></div></div>', '<a class="link" href="#/tokens">查看全部代币 →</a>')
out.append(screen('home-empty', '空 · 尚无发行企业与代币', hero(chips=False, iss='0', tok='0', val='0') + empty_i + empty_t + TRACE))

# 不完整：一枚代币缺初始单位价值；发行企业卡上企业丙 2026-08 无数据（卡片字段按发行企业列表定义）
out.append(screen('home-partial', '数据不完整 · 缺初始单位价值与企业缺月',
                  hero(val='9,350,000.000001', val_sub='1 笔代币缺少初始单位价值，未计入', val_flag=PART) + '<!--@include parts/home-issuers-gap.html-->' + TOKENS_INC + TRACE))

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
                  hero(val=None) + ISSUERS + TOKENS_INC + TRACE))
fail_t = state_sec('02 · TOKENS', '代币', f'<div class="state-box">{ALERT}<div><b>代币暂时无法取得</b><p>本次读取未成功，可重新读取。</p></div>'
                   '<div class="acts"><a class="pill solid" href="#/home">重新读取</a></div></div>',
                   '<a class="link" href="#/tokens">查看全部代币 →</a>')
fail_i = state_sec('01 · ISSUERS', '发行企业', f'<div class="state-box">{ALERT}<b>发行企业暂时无法取得</b></div>',
                   '<a class="link" href="#/issuers">全部企业 →</a>')
out.append(screen('home-fail', '无旧值 · 代币展示暂时无法取得', hero(chips=False) + ISSUERS + fail_t + TRACE))
out.append(screen('home-fail-all', '无旧值 · 全部暂时无法取得',
                  hero(chips=False, iss=None, tok=None, val=None) + fail_i + fail_t + TRACE))

(SRC / '画面.html').write_text(''.join(out), encoding='utf-8')
