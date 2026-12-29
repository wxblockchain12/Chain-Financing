"""阶段 3（WS-760）代币列表与代币详情页面生成器：写出 P3-代币详情/src/画面.html（由 _shared/build.py 拼装为 P3-代币详情/代币详情.html）。

代币卡与代币详情各分区由同一份演示数据生成，公众与资金方画面共用分区片段，避免两套画面数值不一致。
_shared/build.py 会先运行各模块 src/生成.py 再拼装。

画面（data-screen）：
  tokens / tokens-issuer / tokens-empty / tokens-fail / tokens-partial      代币列表
  token / token-funder / token-revert / token-fail / token-repair / token-stale / token-burned / token-missing   代币详情
  token-connect* / token-wallet / token-wallet-stale                      从代币详情连接钱包、当前钱包（复制公共框架画面，背景换成代币详情）
  file-view-bl                                                            底层资产业务文件（提单）原文预览与原件下载
页面数据均为演示数据。规则、校验与异常分支以 P3-代币详情 v2.10、C-公共规则 v2.15 为准。
公众：单位价值与代币价值可见；发行文件、底层资产业务文件等受限内容统一为一处“权限不足”，不随本币是否有该类记录变化。
资金方：文件名称与元数据不脱敏，可预览原文、下载原件；地址按链上原值；内部业务编号、交易流水号等只显示后 4 位。
"""
import pathlib, re

SRC = pathlib.Path(__file__).resolve().parent            # 本模块 src/
SHARED = SRC.parent.parent / '_shared'
OUT = SRC / '画面.html'

WALLET = '0x8A…3F21'
TZ8 = '（UTC+08:00）'
SYNC_OK = '2026-12-10 09:00'
SYNC_OLD = '2026-12-09 09:00'
NET = '示例 EVM 网络'
NET_B = '示例网络 B'

# ======================= DATA（演示数据） =======================
# 代币列表：与首页代币卡、发行企业卡（甲 5、乙 4、丙 3，共 12 枚，已全部销毁 2 枚）一致；按成功铸造时间由近到远
TOKENS = [  # 后缀, 原发行企业, 网络, 未销毁数量, 代币价值（USD，新算值最多 6 位小数）, 有效性, 销毁情况, 代币标准, 资产槽位, 链上代币 ID, 成功铸造时间
    # 按成功铸造时间由近到远；同一筛选条件下顺序稳定。与首页代币卡同源（F、E、D、A、C、K 的标准、槽位、ID、铸造时间与首页一致）
    ('F', '企业丙（演示）', NET, '1,200,000.000000', '1,200,000.00', '有效', '未销毁', 'ERC-3525', 'C', '301', '2026-12-02 10:15'),
    ('E', '企业乙（演示）', NET, '450,000.000000', '450,000.00', '有效', '未销毁', 'ERC-3525', 'B', '202', '2026-11-18 16:40'),
    ('D', '企业甲（演示）', NET, '300,000.000000', '300,000.00', '有效', '未销毁', 'ERC-3525', 'A', '103', '2026-10-21 09:30'),
    ('A', '企业甲（演示）', NET, '800,000.000001', '800,000.000001', '有效', '部分销毁', 'ERC-3525', 'A', '101', '2026-09-15 14:20'),
    ('B', '企业甲（演示）', NET, '500,000.000000', '500,000.00', '失效', '未销毁', 'ERC-3525', 'A', '102', '2026-09-02 11:00'),
    ('J', '企业乙（演示）', NET_B, '0.000000', None, '有效', '全部销毁', 'ERC-1155', None, '5', '2026-08-28 15:20'),
    ('C', '企业乙（演示）', NET_B, '650,000.000000', '650,000.00', '有效', '部分销毁', 'ERC-1155', None, '7', '2026-08-21 16:40'),
    ('G', '企业甲（演示）', NET, '0.000000', None, '有效', '全部销毁', 'ERC-3525', 'A', '105', '2026-07-30 13:50'),
    ('H', '企业丙（演示）', NET, '900,000.000000', '900,000.00', '失效', '未销毁', 'ERC-3525', 'C', '302', '2026-07-22 10:10'),
    ('K', '企业乙（演示）', NET, '380,000.000000', '380,000.00', '有效', '未销毁', 'ERC-3525', 'B', '204', '2026-07-12 11:05'),
    ('L', '企业丙（演示）', NET_B, '520,000.000000', '520,000.00', '有效', '未销毁', 'ERC-1155', None, '9', '2026-06-28 09:45'),
    ('N', '企业甲（演示）', NET, '250,000.000000', '250,000.00', '有效', '未销毁', 'ERC-3525', 'A', '104', '2026-06-15 14:00'),
]
CONTRACT = '0x5FbDB2315678afecb367f032d93F642f64180aa3'
MINT_TX = '0x3b9f6c1e2a7d48b05c91e6f2d0a4b7c38e15f9a26d0c47b1e8a3f5d92c6b0e71'
G_MINT_TX = '0x8d21c07fa94b3e6b5d1c2a0f97e4a83b6c5d1e2f0a9b8c7d6e5f4a3b2c1d0e9f'
VALUE_TX = '0xa7d0c41e9b2f6853d07a1ce4f92b8d3605e7c1a94f2d8b6e03c75a1d9e4b19f3'

# ======================= 小工具 =======================
def ic(name, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true"><use href="#{name}"/></svg>'

def na(text='暂时无法取得'):
    return f'<span class="na">{ic("i-alert")}{text}</span>'

def mask(v):
    return f'<span class="mask">{v}</span>'

def last4(v):   # 平台内部编号只显示后 4 位，其余以 * 代替；合同号、订单号、发票号、提单号、清关单号、保单号、VIN 显示原值（PRD v2.3 编号的保护）
    return mask('****' + v[-4:])

def state_box(title, text='', acts='', empty=False):
    cls = 'state-box empty' if empty else 'state-box'
    icon = ic('i-file') if empty else ic('i-alert')
    p = f'<p>{text}</p>' if text else ''
    a = f'<div class="acts">{acts}</div>' if acts else ''
    return f'<div class="{cls}">{icon}<div><b>{title}</b>{p}</div>{a}</div>'

def screen(sid, group, title, body, nav='tokens', **attrs):
    extra = ''.join(f' data-{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return (f'<div class="screen" data-screen="{sid}" data-nav="{nav}" data-group="{group}" data-title="{title}"{extra}>\n'
            f'{body}\n</div><!--/screen-->')

def f(label, value, cls=''):
    c = f' class="f {cls}"' if cls else ' class="f"'
    return f'<div{c}><span>{label}</span><b>{value}</b></div>'

def fm(label, value, cls=''):   # 等宽长值（地址、哈希）
    c = f'f {cls}'.strip()
    return f'<div class="{c}"><span>{label}</span><b class="mono">{value}</b></div>'

# 链上值：缩写展示，完整值可复制；合约地址与交易哈希另可打开对应网络的区块链浏览器
COPY_I = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>'
          '<path d="M5 15V6a2 2 0 0 1 2-2h9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>')
EXT_I = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M19 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h4" '
         'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')

def short(v):
    return f'{v[:6]}…{v[-4:]}'

def hx(v, kind='addr'):
    """kind：addr 链上地址（缩写 + 复制）；contract 合约地址、tx 交易哈希（缩写 + 复制 + 区块链浏览器）；hash 文件哈希（完整值 + 复制）"""
    label = {'addr': '复制完整地址', 'contract': '复制完整合约地址', 'tx': '复制完整交易哈希', 'hash': '复制完整文件哈希'}[kind]
    acts = f'<button class="hx-b" type="button" data-copy="{v}" title="{label}" aria-label="{label}">{COPY_I}</button>'
    if kind in ('contract', 'tx'):
        acts += f'<button class="hx-b" type="button" data-explorer="{kind}" title="在区块链浏览器中打开" aria-label="在区块链浏览器中打开">{EXT_I}</button>'
    if kind == 'hash':   # 文件哈希不是链上地址：按完整值展示，可复制，无区块链浏览器入口（PRD DISC-01-AC45）
        return f'<span class="hx full"><span class="mono">{v}</span>{acts}</span>'
    return f'<span class="hx"><span class="mono" title="{v}">{short(v)}</span>{acts}</span>'

def fx(label, v, kind='addr', cls=''):
    return f(label, hx(v, kind), cls)

def fgrid(*items, cols=''):
    c = f'fgrid {cols}'.strip()
    return f'<div class="{c}">' + ''.join(items) + '</div>'

def tag(text, kind='neutral'):
    return f'<span class="tag {kind}">{text}</span>'

def sec(key, idx, title, meta, body, link='', bare=False):   # 分组内的分区（h3）；bare：不出分区标题
    note = f'<p class="sec-meta">{meta}</p>' if meta else ""
    if bare:
        return f'<section class="sec tsec" data-sec="{key}">{body}</section>'
    return (f'<section class="sec tsec" data-sec="{key}"><div class="sec-t"><div><span class="idx">{idx}</span><h3>{title}</h3>'
            f'{note}</div>{link}</div>{body}</section>')

def grp(key, idx, title, note, body):   # 信息分组：代币信息（结构化 + 发行文件）／底层资产（结构化 + 业务文件）／融资（结构化）
    n = f'<p>{note}</p>' if note else ''
    return (f'<section class="grp" data-sec="{key}"><div class="grp-h"><span class="idx">{idx}</span><h2>{title}</h2>{n}</div>'
            f'{body}</section>')

def panel(*parts, cls=''):
    c = f'panel {cls}'.strip()
    return f'<div class="{c}">' + ''.join(parts) + '</div>'

def sub(title, note='', right=''):
    n = f'<span>{note}</span>' if note else ''
    return f'<div class="sub-h"><b>{title}</b>{n}{right}</div>'

def lock_line(what, href='#/token-connect', btn='连接钱包'):
    return (f'<div class="lock-line">{ic("i-lock")}<span><b>权限不足</b> · {what}</span>'
            f'<a class="pill" href="{href}">{btn}</a></div>')

def table(head, rows, num=()):
    h = ''.join(f'<th{" class=\"n\"" if i in num else ""}>{x}</th>' for i, x in enumerate(head))
    body = []
    for r in rows:
        cls = ''
        if isinstance(r, tuple) and r and r[0] == '__void__':
            cls, r = ' class="void"', r[1]
        body.append(f'<tr{cls}>' + ''.join(f'<td{" class=\"n\"" if i in num else ""}>{x}</td>' for i, x in enumerate(r)) + '</tr>')
    return f'<div class="tbl-x" tabindex="0"><table class="ltable"><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

def doc(title, right, items):
    dl = ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in items)
    return f'<div class="doc"><div class="doc-h"><b>{title}</b><span>{right}</span></div><dl>{dl}</dl></div>'

def got(t):
    return f'取得 {t}{TZ8}'

# ======================= 代币卡与代币列表 =======================
NET_B_SVG = ('<svg class="net-i net-b" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.8 20 7.4v9.2L12 21.2 4 16.6V7.4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>'
             '<path d="M12 8v8M8.5 10l7 4M15.5 10l-7 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>')

def net_ic(net):   # 网络图标：实际由网络配置提供，演示两种
    return NET_B_SVG if net == NET_B else '<svg class="net-i" viewBox="0 0 24 24" aria-hidden="true"><use href="#net"/></svg>'

CHEV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-chev"/></svg>'
SEARCH_I = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/>'
            '<path d="m16 16 4.5 4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>')

PARTIAL = {'C': {'qty'}, 'B': {'valid'}, 'H': {'val'}, 'A': {'stale'}}
EFFECTIVE = '2026-11-25 11:00'
QTY_AT = '2026-12-10 09:00'
STALE = '<span class="flag stale">未更新</span>'

ISSUER_ROUTES = {'企业甲（演示）': 'issuer', '企业乙（演示）': 'issuer-b', '企业丙（演示）': 'issuer-c'}

def issuer_link(iss):
    return f'<a class="t-iss" href="#/{ISSUER_ROUTES[iss]}">{iss}</a>'

def token_href(s, fail):
    if s == 'A':
        return 'token-stale' if fail else 'token'
    if s == 'G':
        return 'token-burned'
    return 'token-' + s.lower() + ('-partial' if fail else '')

def metrics(t, fail):
    """列表、卡片及摘要共用同一份静态字段。空字符串保留列位，不代入零。"""
    s, _, _, qty, val, valid, burn, *_ = t
    q = na() if 'qty' in fail else f'{qty}<small>DEMO-{s}</small>'
    v = ''
    if 'qty' not in fail and 'val' not in fail:
        v = '<span class="muted-v">不形成</span>' if burn == '全部销毁' else f'{val}<small>USD</small>'
    validity = na() if 'valid' in fail else tag(valid, 'ok' if valid == '有效' else 'warn')
    burnt = '' if 'qty' in fail else tag(burn, 'info' if burn == '部分销毁' else 'neutral')
    return q, v, validity, burnt

def stale_note(fail, card=False):
    if 'stale' not in fail:
        return ''
    return (f'<div class="p3-old">{"" if card else STALE}<span>单位价值生效 {EFFECTIVE}{TZ8}</span>'
            f'<span>最近成功取得 {SYNC_OLD}{TZ8}</span></div>')

def coin(burn, size='sm'):
    gray = ' style="filter:grayscale(1);opacity:.55"' if burn == '全部销毁' else ''
    return (f'<span class="t-ico {size}" aria-hidden="true"><svg class="t-icon" viewBox="0 0 200 200"{gray}>'
            '<use href="#coin"/></svg></span>')

def tcard(t, fail):
    s, iss, net, _, _, _, burn, std, slot, tid, minted = t
    q, v, vt, bt = metrics(t, fail)
    q_html = f'<div><span>未销毁数量</span>{q if "qty" in fail else f"<b>{q}</b>"}</div>'
    flag = STALE if 'stale' in fail else ''
    v_html = f'<div><span>代币价值</span><b>{v}</b>{flag}</div>' if v else ''
    slot_row = (f'<div><span>资产槽位 · 链上代币 ID</span><b>{slot} · {tid}</b></div>' if slot
                else f'<div><span>链上代币 ID</span><b>{tid}</b></div>')
    if 'valid' in fail:
        vt = na('有效性暂时无法取得')
    return (f'<article class="tcard"><a class="tc-cover" href="#/{token_href(s, fail)}" aria-label="查看 示例应收代币 {s} 详情"></a>'
            f'<div class="t-top">{coin(burn, "")}<div class="t-id"><span class="t-name">示例应收代币 {s}</span>{issuer_link(iss)}</div>'
            f'<span class="t-net">{net_ic(net)}{net}</span></div>'
            f'<div class="t-metrics">{q_html}{v_html}</div>{stale_note(fail, card=True)}'
            f'<div class="t-rows"><div><span>代币符号 · 代币标准</span><b>DEMO-{s} · {std}</b></div>{slot_row}'
            f'<div><span>成功铸造时间</span><b>{minted}{TZ8}</b></div></div><div class="t-tags">{vt}{bt}</div></article>')

def trow(t, fail):
    s, iss, net, _, _, _, burn, std, slot, tid, minted = t
    q, v, vt, bt = metrics(t, fail)
    href = token_href(s, fail)
    return (f'<tr data-href="#/{href}"><td><div class="tt-tok">{coin(burn)}'
            f'<a class="tt-name" href="#/{href}">示例应收代币 {s}</a></div></td>'
            f'<td>{issuer_link(iss)}</td><td><span class="tt-net">{net_ic(net)}{net}</span></td>'
            f'<td class="r">{q}</td><td class="r">{v}{stale_note(fail)}</td>'
            f'<td>{vt}</td><td>{bt}</td><td class="tn">{minted[:10]}<small>{minted[11:]}</small></td>'
            f'<td class="tn">DEMO-{s}</td><td class="tn">{std}</td><td>{slot or ""}</td><td>{tid}</td></tr>')

COLUMNS = ['代币名称', '原发行企业', '网络', '未销毁数量', '代币价值', '有效性', '销毁情况',
           f'成功铸造时间<small>{TZ8}</small>', '代币符号', '代币标准', '资产槽位', '链上代币 ID']
TT_HEAD = '<thead><tr>' + ''.join(f'<th scope="col" class="{"r" if i in (3, 4) else ""}">{v}</th>'
                                    for i, v in enumerate(COLUMNS)) + '</tr></thead>'

GRID_I = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/></svg>'
LIST_I = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.8" cy="6" r="1.2"/><circle cx="4.8" cy="12" r="1.2"/><circle cx="4.8" cy="18" r="1.2"/></svg>'
VIEW_TOGGLE = ('<div class="vt" role="group" aria-label="展示方式">'
               f'<button type="button" data-tview="cards" aria-pressed="false" title="卡片" aria-label="卡片">{GRID_I}</button>'
               f'<button type="button" data-tview="table" aria-pressed="true" title="列表" aria-label="列表">{LIST_I}</button></div>')

# 静态样例中的可选集合，未知有效性不属于任何有效性选项。
def choices(label, column, values):
    return [(label, '')] + [(v, ''.join(t[0] for t in TOKENS if t[column] == v)) for v in values]

FILTERS = [
    ('issuer', '原发行企业', choices('全部企业', 1, ['企业甲（演示）', '企业乙（演示）', '企业丙（演示）'])),
    ('net', '网络', choices('全部网络', 2, [NET, NET_B])),
    ('valid', '有效性', choices('全部', 5, ['有效', '失效']))
]

def dropdown(key, label, choices, selected, opened, partial):
    options = []
    for i, (name, ids) in enumerate(choices):
        if partial and key == 'valid':
            ids = ''.join(k for k in ids if 'valid' not in PARTIAL.get(k, ()))
        text = (net_ic(name) if key == 'net' and i else '') + name
        count = f'<small>{len(ids)} 枚</small>' if key == 'issuer' and i else ''
        options.append(f'<a role="option" href="#/tokens" data-ids="{ids}" aria-selected="{str(i == selected).lower()}"><span>{text}</span>{count}</a>')
        if i == selected:
            value = text
    search = (f'<label class="dd-search">{SEARCH_I}<input type="search" data-dd-search placeholder="输入企业名称搜索" aria-label="搜索原发行企业"></label>'
              if key == 'issuer' else '')
    return (f'<div class="dd{" open" if opened else ""}" data-filter="{key}">'
            f'<button type="button" class="dd-btn" aria-haspopup="listbox" aria-expanded="{str(opened).lower()}">'
            f'<span class="dd-l">{label}</span><b>{value}</b>{CHEV}</button>'
            f'<div class="ddm{" wide" if search else ""}"{"" if opened else " hidden"}>{search}'
            f'<div class="dd-opts" role="listbox" aria-label="{label}">{"".join(options)}</div>'
            '<p class="dd-empty" hidden>没有匹配的企业</p></div></div>')

def fbar(sid):
    initial = (1, 2, 0) if sid == 'tokens-empty' else (ISSUER_FILTERS.get(sid, 0), 0, 0)
    menus = ''.join(dropdown(*spec, i, sid == 'tokens-dd-' + spec[0], sid == 'tokens-partial')
                    for spec, i in zip(FILTERS, initial))
    return ('<div class="fbar">' + menus + '<a class="clear" href="#/tokens" hidden>清除筛选</a>' + VIEW_TOGGLE + '</div>')

def retry(target, primary=False):
    return f'<a class="pill{" solid" if primary else ""}" data-retry href="#/{target}">重新读取</a>'

def grid(sid):
    partial = sid == 'tokens-partial'
    failed = sid == 'tokens-more-fail'
    cards, rows = [], []
    for i, t in enumerate(TOKENS):
        key = t[0]
        fail = PARTIAL.get(key, set()) if partial else set()
        attrs = f' data-token="{key}"'
        if i >= 9 and sid != 'tokens-more':
            attrs += ' hidden' if failed else ' data-more hidden'
        cards.append(tcard(t, fail).replace('<article ', f'<article{attrs} ', 1))
        rows.append(trow(t, fail).replace('<tr ', f'<tr{attrs} ', 1))
    row_html = '\n'.join(rows)
    table = (f'<div class="ttable" tabindex="0" role="region" aria-label="代币列表"><table class="tt">{TT_HEAD}'
             f'<tbody>{row_html}</tbody></table></div>')
    if failed:
        load = (f'<div class="ld fail" role="status">{ic("i-alert")}<span>更多代币暂时无法取得</span>'
                '<a class="pill" data-retry href="#/tokens-more">重新加载</a></div>')
    else:
        load = '' if sid == 'tokens-more' else '<div class="ld" data-autoload role="status"><span class="spin" aria-hidden="true"></span><span>正在加载更多代币…</span></div>'
    end = '<p class="ld-end" role="status" hidden><span>已全部加载</span> · <span data-count></span></p>'
    empty = state_box('当前筛选条件下没有代币', acts='<a class="pill solid clear" href="#/tokens">清除筛选</a>', empty=True)
    return '<div class="tokens whole tv-cards">\n' + '\n'.join(cards) + f'</div>{table}{load}{end}{empty}'

S = ['<!-- WS-760 · 由 src/生成.py 生成，请改生成器。 -->']
ISSUER_FILTERS = {'tokens-issuer': 1, 'tokens-issuer-b': 2, 'tokens-issuer-c': 3}
LISTS = {
    'tokens': '默认 · 全部代币',
    'tokens-dd-issuer': '原发行企业 · 单选与搜索',
    'tokens-dd-net': '网络 · 单选',
    'tokens-dd-valid': '有效性 · 单选',
    'tokens-cards': '卡片展示',
    'tokens-more': '滚动加载 · 已全部加载',
    'tokens-more-fail': '滚动加载 · 下一批暂时无法取得',
    'tokens-issuer': '从企业甲进入 · 保留返回入口',
    'tokens-issuer-b': '企业乙 · 4 枚',
    'tokens-issuer-c': '企业丙 · 3 枚',
    'tokens-empty': '无匹配 · 企业甲与示例网络 B',
    'tokens-fail': '列表暂时无法取得',
    'tokens-partial': 'A 估值未更新 · B 有效性、C 数量读取失败 · H 单位价值缺失',
}
for sid, title in LISTS.items():
    back = ''
    if sid in ISSUER_FILTERS:
        name = FILTERS[0][2][ISSUER_FILTERS[sid]][0]
        back = f'<a class="back" href="#/{ISSUER_ROUTES[name]}">← 返回 {name}</a>'
    action = retry('tokens') if sid == 'tokens-partial' else ''
    body = state_box('代币列表暂时无法取得', acts=retry('tokens', True)) if sid == 'tokens-fail' else fbar(sid) + grid(sid)
    page = f'<div class="wrap page p3-list">{back}<div class="page-head"><h1>代币</h1>{action}</div>{body}</div>'
    if sid == 'tokens':
        # 构建器按语言复制正文，模块交互及样式只内联一次。
        page += '<div data-en="" data-p3-assets><style><!--@include tokens.css--></style><script><!--@include tokens.js--></script></div>'
    attrs = {'tview': 'cards'} if sid == 'tokens-cards' else {}
    S.append(screen(sid, '代币列表', title, page, connect='token-connect', **attrs))

# ======================= 代币详情：分区片段 =======================
def thead(funder, burned=False, stale_val=False):
    """页头：辨认信息 + 成功铸造数量、未销毁数量、代币价值三项关键数字（评审要求保留）。
    代币价值 = 未销毁数量 × 当前有效单位价值（USD），与代币列表、首页代币卡同值。"""
    if burned:
        name, sym, burn = '示例应收代币 G', 'DEMO-G', '全部销毁'
        kp = [('成功铸造数量', '250,000.000000<small>DEMO-G</small>', ''),
              ('未销毁数量', '0.000000<small>DEMO-G</small>', ''),
              ('代币价值', '不形成', '')]
    else:
        name, sym, burn = '示例应收代币 A', 'DEMO-A', '部分销毁'
        val_note = STALE if stale_val else ''
        kp = [('成功铸造数量', '1,000,000.000001<small>DEMO-A</small>', ''),
              ('未销毁数量', '800,000.000001<small>DEMO-A</small>', ''),
              ('代币价值', '800,000.000001<small>USD</small>', val_note)]
    gray = ' style="filter:grayscale(1);opacity:.55"' if burned else ''
    iss_href = 'issuer-funder' if funder else 'issuer'
    k = ''.join(f'<div class="kv"><span>{a}</span><b>{b}</b>{f"<em>{c}</em>" if c else ""}</div>' for a, b, c in kp)
    return (f'<section class="thead"><div class="th-id">'
            f'<span class="t-ico xl" aria-hidden="true"><svg class="t-icon" viewBox="0 0 200 200"{gray}><use href="#coin"/></svg><svg class="net-badge" viewBox="0 0 24 24"><use href="#net"/></svg></span>'
            f'<div><div class="th-title"><h1>{name}</h1>{tag("有效", "ok")}{tag(burn, "neutral" if burned else "info")}</div>'
            f'<p class="t-sub"><span class="sym">{sym}</span> · ERC-3525 · 应收账款代币 · <span class="nw">{net_ic(NET)}{NET} · 链 ID 31337</span></p>'
            f'<p class="th-iss">原发行企业　<a href="#/{iss_href}">企业甲（演示）</a><span class="meta">中国香港</span></p></div></div>'
            f'<div class="th-kpis">{k}</div></section>')

def seg(sid, funder, asset_files=True):
    """两种身份同一套分组；公众的受限分组都定位到同一个“权限不足”区块，不随本币是否有该类记录变化"""
    if funder:
        items = [('g-token', '代币信息'), ('files', '发行文件'), ('g-asset', '底层资产')]
        if asset_files:
            items.append(('asset-files', '底层资产业务文件'))
        items.append(('g-fin', '融资'))
    else:
        lk = ic('i-lock')
        items = [('g-token', '代币信息')] + [('locked', lk + x) for x in ('发行文件', '底层资产', '底层资产业务文件', '融资')]
    a = ''.join(f'<a href="#/{sid}" data-jump="{k}"{" aria-current=\"true\"" if i == 0 else ""}>{v}</a>' for i, (k, v) in enumerate(items))
    return f'<nav class="seg" aria-label="代币详情分区">{a}</nav>'

def sec_identity(funder, burned=False):
    tid = '105' if burned else '101'
    items = [f('来源发行平台', '示例代币发行平台（演示）'), f('业务代币编号', last4(f'TK-2026-000{tid}')),
             f('发行合约名称', 'DemoReceivableToken'), f('发行合约地址', hx(CONTRACT, 'contract')), f('资产槽位', 'A'), f('链上代币 ID', tid)]
    return sec('id', 'A1 · IDENTITY', '代币身份', '', panel(fgrid(*items, cols='c3')))

def sec_issue(funder, burned=False):
    if burned:
        pub = [f('成功铸造数量', '250,000.000000 DEMO-G'), f('数量精度', '6 位小数'), f('成功铸造时间', '2026-07-30 13:50（UTC+08:00）')]
    else:
        pub = [f('成功铸造数量', '1,000,000.000001 DEMO-A'), f('数量精度', '6 位小数'), f('成功铸造时间', '2026-09-15 14:20（UTC+08:00）')]
    body = [fgrid(*pub, cols='c3')]
    if funder:
        if burned:
            more = [f('发行时原币金额', '918,125.00 AED'), f('到期记录', '2026-11-28（UTC+04:00）<small>依据：应收账款到期日（发行记录）</small>'),
                    f('成功发行申请', last4('AP-2026-000707')), f('底层资产', f'<a class="link" href="#/token-burned" data-jump="asset">应收 {last4("RCV-2026-000341")}</a>'),
                    fx('成功交易凭据', G_MINT_TX, 'tx', 'span2'),
                    fx('铸造到账地址', '0x70997970C51812dc3A010C7d01b50e0d17dc79C8', 'addr', 'span2')]
        else:
            more = [f('发行时原币金额', '3,672,500.00 AED'), f('到期记录', '2027-01-27（UTC+04:00）<small>依据：应收账款到期日（发行记录）</small>'),
                    f('成功发行申请', last4('AP-2026-000915')), f('底层资产', f'<a class="link" href="#/token-funder" data-jump="asset">应收 {last4("RCV-2026-000588")}</a>'),
                    fx('成功交易凭据', MINT_TX, 'tx', 'span2'), fx('铸造到账地址', '0x70997970C51812dc3A010C7d01b50e0d17dc79C8', 'addr', 'span2')]
        body.append(fgrid(*more, cols='c4'))
    return sec('issue', 'A2 · ISSUANCE', '成功发行', '', panel(*body))

def burn_panel(funder, burned=False):
    if burned:
        tiles = fgrid(f('成功销毁数量', '250,000.000000 DEMO-G'), f('未销毁数量', '0.000000 DEMO-G'), cols='')
        ratio = ''
        recs = [('2026-10-30 09:12（UTC+08:00）', '150,000.000000 DEMO-G', '本平台', '0x1f…'), ('2026-11-29 15:40（UTC+08:00）', '100,000.000000 DEMO-G', '本平台', '0x2e…')]
        cover = '全部成功铸造与销毁记录，无非平台入口销毁'
        prog = ''
    else:
        tiles = fgrid(f('成功销毁数量', '200,000.000000 DEMO-A'), f('未销毁数量', '800,000.000001 DEMO-A'), cols='')
        ratio = ('<div class="ratio"><div class="segbar" role="img" aria-label="未销毁 800,000.000001，成功销毁 200,000.000000">'
                 '<i class="s1" style="flex:800000"><title>未销毁 800,000.000001 DEMO-A</title></i><i class="s2" style="flex:200000"><title>成功销毁 200,000.000000 DEMO-A</title></i></div>'
                 '<div class="legend"><span><i class="sw s1"></i>未销毁</span><span><i class="sw s2"></i>成功销毁</span></div></div>')
        recs = [('2026-11-20 10:05（UTC+08:00）', '150,000.000000 DEMO-A', '本平台', '0x4c…'), ('2026-11-28 16:30（UTC+08:00）', '50,000.000000 DEMO-A', '非平台入口', '0x9a…')]
        cover = '全部成功铸造与销毁记录，含 1 笔非平台入口销毁'
        prog = ('<div class="f"><span>销毁进度</span><b>确认中 30,000.000000 DEMO-A <small>发起 2026-12-09 18:20（UTC+08:00）· 未计入成功销毁</small></b></div>')
    if funder:
        tx = {'0x4c…': '0x4c7e2d91b05f3a68e1c4d7b29a0f6e83c5d2b19a7e4f08c36d1a5b92e7f0a19d',
              '0x9a…': '0x9a03f6c18e2b5d74a09c3e1f6b8d27a45c0e9b13f7a2d68e4b1c05d93f6a5be2',
              '0x1f…': '0x1f6b9e2c47a0d38f15c6e2b9d04a7f83c1e5b28d6f09a4c73e2b1d58a9f07c30',
              '0x2e…': '0x2e9d14b7f0c83a62e5d19b4c7a0f2e86d3b51c9a4e07f62d8b3c1a95e6f204af'}
        rows = [(t, q, src, hx(tx[h], 'tx')) for t, q, src, h in recs]
        rec = table(['成功销毁时间', '数量', '入口', '成功凭据'], rows, num=(1,))
    else:
        rec = table(['成功销毁时间', '数量'], [(t, q) for t, q, _, _ in recs], num=(1,))
    cover = f'数量统计时间 {QTY_AT}{TZ8} · {cover}'
    if not funder:   # 公众：有效性与销毁合为一块
        tiles = tiles.replace('<div class="fgrid">', '<div class="fgrid c3">' + f('有效性', tag('有效', 'ok')), 1)
        return panel(*[p for p in (tiles, ratio, rec, f'<p class="note">{cover}</p>') if p])
    parts = [sub('销毁'), tiles, ratio, rec, prog, f'<p class="note">{cover}</p>']
    return panel(*[p for p in parts if p])

def hold_panel(funder, burned=False, fail=False):
    valid = tag('有效', 'ok')
    v = fgrid(f('有效性', valid), f('有效性依据', '发行端有效性结果<small>2026-12-10 08:00（UTC+08:00）</small>'), cols='')
    if burned:
        return panel(sub('持有与有效性'), v)
    if fail:
        return panel(sub('持有与有效性'), v,
                     state_box('当前持有暂时无法取得', acts=retry('token-repair')))
    rows = [(hx('0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc'), '企业乙（演示）', '600,000.000001 DEMO-A'),
            (hx('0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65'), '<span class="prot">企业未确认</span>', '200,000.000000 DEMO-A')]
    return panel(sub('持有与有效性'), v,
                 sub('当前持有', f'{NET} · 链上查询时点 2026-12-10 08:55（UTC+08:00）'),
                 table(['持有地址', '持有企业', '数量'], rows, num=(2,)))

def sec_hold(funder, burned=False, fail=False):
    if not funder:
        return sec('hold', 'A3 · HOLDING &amp; BURN', '有效性与销毁', got(SYNC_OK), burn_panel(False, burned))
    lay = 'g2 even' if not burned else 'stack'
    return sec('hold', 'A3 · HOLDING &amp; BURN', '持有、有效性与销毁', got(SYNC_OK),
               f'<div class="{lay}">{hold_panel(funder, burned, fail)}{burn_panel(funder, burned)}</div>')

def sec_value(funder, burned=False, stale=False):
    INIT = tag('初始', 'neutral')
    CUR = '' if stale else tag('当前有效', 'ok')
    flag = STALE if stale else ''
    effective = '2026-07-30 13:50' if burned else EFFECTIVE
    amount = '不形成' if burned else f'800,000.000001 USD {flag}'
    pub = fgrid(f('单位价值' if stale else '当前有效单位价值', f'1.00 USD {flag}<small>生效 {effective}{TZ8}</small>'),
                f('代币价值', f'{amount}<small>数量统计时间 {QTY_AT}{TZ8}</small>'))
    if burned:
        hist = [('2026-07-30 13:50（UTC+08:00）', INIT + CUR, '—', '1.00 USD', '250,000.00 USD', hx(G_MINT_TX, 'tx'))]
    else:
        hist = [('2026-09-15 14:20（UTC+08:00）', INIT, '—', '1.00 USD', '1,000,000.000001 USD', hx(MINT_TX, 'tx')),
                ('2026-10-20 10:00（UTC+08:00）', '', '1.00 USD', '0.98 USD', '980,000.000001 USD', hx('0x6e12a4f9c07d3b85e2a61f0c94d7b3e28a5c1f06d9e4b72a3c8f15e0d6a2b4c8', 'tx')),
                (f'{EFFECTIVE}{TZ8}', CUR, '0.98 USD', '1.00 USD', '850,000.000001 USD', hx(VALUE_TX, 'tx'))]
    meta = f'单位价值最近成功取得 {SYNC_OLD if stale else SYNC_OK}{TZ8}'
    parts = [pub]
    if funder:
        parts.append(sub('成功变动记录'))
        parts.append(table(['生效时间', '标记', '调整前', '调整后', '对应代币价值', '交易'], hist, num=(2, 3, 4)))
    return sec('value', 'A4 · VALUE', '单位价值与代币价值', meta, panel(*parts))

FILES = [  # 类别, 名称, 所属, 提供方及类型, 提供时间, 哈希, 原件 (view|none|void)
    ('本笔铸造依据', '铸造依据确认书_DEMO-A.pdf', '发行申请 ' + last4('AP-2026-000915'), '企业甲（演示）· 发行企业', '2026-09-12', '0x7a41c9…e3d0', 'btn'),
    ('实际发行或持有人权利文件', '持有人权利协议_DEMO-A.pdf', '示例应收代币 A', '示例律师事务所（演示）· 法律机构', '2026-09-10', '0x9f3c2a…5d6e', 'view'),
    ('相关托管／法律／审计材料', '托管确认函.pdf', '示例应收代币 A', '示例托管机构（演示）· 托管机构', '2026-09-11', '0x2c8e51…a7b4', 'btn'),
    ('相关托管／法律／审计材料', '机构审计报告.pdf', '发行申请 ' + last4('AP-2026-000915'), '示例会计师事务所（演示）· 审计机构', '2026-09-13', '', 'btn'),
    ('相关托管／法律／审计材料', '智能合约审计证明', 'DemoReceivableToken', '示例安全审计机构（演示）· 合约审计机构', '2026-08-28', '0x51f0d7…c2e9', 'none'),
    ('相关托管／法律／审计材料', '法律意见书（初稿）.pdf', '发行申请 ' + last4('AP-2026-000915'), '示例律师事务所（演示）· 法律机构', '2026-09-05', '0x0be6a3…77f1', 'void'),
]

KNOWN_HASH = {'0x9f3c2a…5d6e': '0x9f3c2a7d51e8b04c6a1f2e93d7b58c40a6e1d2f39b7c84a05e6d1f2a3b4c5d6e',
              '0x3f61…b7d2': '0x3f61a9d0c27e84b51f6d3a02e9c8b7f45d1a6e30c9b28f7d4e15a0c6b3f9b7d2'}

def full_hash(abbr):
    """演示数据：目录中的文件哈希为缩写，补成完整 32 字节值，可复制完整值（DISC-01-AC45）；与预览侧栏已有的完整值一致。"""
    if abbr in KNOWN_HASH:
        return KNOWN_HASH[abbr]
    import hashlib
    head, tail = abbr.split('…')
    mid = hashlib.sha256(abbr.encode()).hexdigest()
    return (head + mid)[:66 - len(tail)] + tail

def frow(name, meta, hashv, act, void=False):
    h = f'<span class="fh">哈希 {hx(full_hash(hashv), "hash")}</span>' if hashv else ''
    return (f'<div class="frow{" void" if void else ""}">{ic("i-file")}<div class="fn"><b>{name}</b><span>{meta}</span>{h}</div>'
            f'<div class="fa">{act}</div></div>')

DL = '<button class="pill" type="button">下载</button>'

def file_act(kind, href='#/file-view'):
    """原件可得：预览（打开原文）+ 下载（与预览相同的原件）；明确无原件：不提供预览和下载，记录与哈希照常。"""
    if kind == 'view':
        return f'<a class="pill" href="{href}">预览</a>{DL}'
    if kind == 'btn':
        return f'<button class="pill" type="button">预览</button>{DL}'
    if kind == 'none':
        return '<span class="muted">无原件</span>'
    return ''

def sec_files(funder, burned=False):
    # 仅资金方调用：发行文件对公众不展示，公众只在“更多内容”的统一权限不足中看到“发行文件”一项
    if burned:
        rows = [frow('铸造依据确认书_DEMO-G.pdf', '本笔铸造依据 · 发行申请 ' + last4('AP-2026-000707') + ' · 企业甲（演示）· 发行企业 · 提供 2026-07-28', '0x44be07…91ac', file_act('btn')),
                frow('持有人权利协议.pdf', '实际发行或持有人权利文件 · 示例律师事务所（演示）· 法律机构 · 提供 2026-07-26', '0x6d1f3a…b250', file_act('btn'))]
        return sec('files', 'A5 · ISSUE FILES', '发行文件', got(SYNC_OK), panel('<div class="flist">' + ''.join(rows) + '</div>'))
    # 与底层资产业务文件一致：不分小标题，逐份列出；文件类别写在每份文件的说明行开头
    rs = []
    for c, n, own, prov, t, h, k in FILES:
        meta = f'{c} · ' + (f'{own} · ' if not own.startswith('示例应收代币') else '') + f'{prov} · 提供 {t}（UTC+08:00）'
        if k == 'void':
            meta += ' · 已被替代（2026-09-10 16:00（UTC+08:00））'
            rs.append(frow(n, meta, h, tag("已被替代", "warn") + file_act('btn'), void=True))
        else:
            rs.append(frow(n, meta, h, file_act(k)))
    return sec('files', 'A5 · ISSUE FILES', '发行文件', got(SYNC_OK),
               panel('<div class="flist">' + ''.join(rs) + '</div>'))

def sec_locked():
    groups = [('代币信息', ['成功发行凭据、到账地址与发行时金额', '当前持有与有效性依据', '销毁进度与销毁凭据', '初始单位价值与变动记录', '发行文件']),
              ('底层资产', ['底层可信资产', '有效确权申请', '合同与发票', '本笔应收回款', '上游采购与付款', '下游销售与收款', '业务资料', '提单航程与到港', '底层资产业务文件']),
              ('融资', ['准入与当前融资占用', '质押记录', '融资项目'])]
    cols = ''.join(f'<div class="lk-g"><h4>{g}</h4><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></div>' for g, xs in groups)
    body = (f'<div class="lock-panel tall">{ic("i-lock", "ic lk")}<div><b>权限不足</b><p>以下内容登录后查看。</p><div class="lk-cols">{cols}</div></div>'
            '<a class="pill solid" href="#/token-connect">连接钱包</a></div>')
    return f'<section class="sec tsec" data-sec="locked">{body}</section>'

# ----- 底层可信资产（资金方） -----
def sec_asset(burned=False):
    if burned:
        rcv = fgrid(f('应收编号', last4('RCV-2026-000341')), f('主发票', 'INV-2026-0528'), f('应收账款类型', '一般商品贸易应收'),
                    f('债权人', '企业甲（演示）<small>中国香港</small>'), f('债务人', '示例买方 Q（演示）<small>阿联酋</small>'),
                    f('原始金额', '918,125.00 AED'), f('已有 USD 参考值', '250,000.00 USD<small>汇率 3.6725 · 生效 2026-05-28</small>'),
                    f('应收账款日期与账期', '2026-05-28 · 180 天'), f('到期', '已到期<small>到期日 2026-11-28 · 适用 2026-12-10</small>'), cols='c3')
        cfm = fgrid(f('有效确权申请', last4('CA-2026-000609')), f('债务人确认', '已确认<small>2026-06-04 11:20（UTC+04:00）</small>'),
                    f('运营审核', '审核通过<small>2026-06-10 15:00（UTC+08:00）</small>'), cols='c3')
        pay = table(['收款日期', '付款方', '收款方', '原币整笔', '计入本笔', '美元结果'],
                    [('2026-11-26', '示例买方 Q（演示）', '企业甲（演示）', '918,125.00 AED', '918,125.00 AED', '250,000.00 USD<small>汇率 3.6725 · 2026-11-26</small>')], num=(3, 4, 5))
        return sec('asset', 'B1 · TRUSTED ASSET', '底层可信资产', got(SYNC_OK),
                   panel(sub('应收'), rcv)
                   + panel(sub('有效确权申请'), cfm)
                   + panel(sub('本笔应收回款', '美元已收 250,000.00 USD · 待收 0.00 USD · 回款比率 100.00% · 已收清 · 适用 2026-11-26'), pay))
    rcv = fgrid(f('应收编号', last4('RCV-2026-000588')), f('主发票', 'INV-2026-0731' + '<small>与本笔应收一一对应</small>'), f('应收账款类型', '跨境贸易应收'),
                f('权利摘要', '一般贸易 · T/T 180 天 · 转让已登记'),
                f('债权人', '企业甲（演示）<small>中国香港</small>'), f('债务人', '示例买方 K（演示）<small>阿联酋</small>'),
                f('原始金额', '3,672,500.00 AED'), f('已有 USD 参考值', '1,000,000.00 USD<small>汇率 3.6725 · 生效 2026-07-31</small>'),
                f('应收账款日期', '2026-07-31'), f('账期', '180 天<small>主发票日期起算</small>'), f('到期', '未到期<small>到期日 2027-01-27 · 适用 2026-12-10</small>'), f('ERP 对照日期', '2026-08-02'), cols='c4')
    p1 = panel(sub('应收'), rcv)

    cfm = fgrid(f('申请编号', last4('CA-2026-000821')),
                f('债务人确认', '已确认<small>2026-08-12 14:00（UTC+04:00）</small>'), f('运营审核', '审核通过<small>2026-08-20 10:30（UTC+08:00）</small>'), cols='c3')
    basis = fgrid(f('审核当次应收金额', '3,672,500.00 AED'), f('审核当次单据', '主合同、主发票、提单 2 份'),
                  f('存证时间', '2026-08-20 10:32（UTC+08:00）'), fx('存证凭证', '0xd4e8a1f07b3c96e25a10f4d8c7b2e9a3f6c05d18b7e2a94c3f1d06b8e5a7c210', 'tx'), cols='c4')
    cmp_rows = [('主发票日期', '2026-07-31', '2026-07-31'), ('交易双方', '企业甲（演示）／Sample Buyer K LLC', '企业甲（演示）／示例买方 K（演示）'),
                ('金额与币种', '3,672,500.00 AED', '3,672,500.00 AED'), ('账期', '180 天', '180 天'), ('车辆与主发票单价', '12 辆 · 306,041.67 AED／辆', '12 辆 · 306,041.67 AED／辆')]
    p2 = panel(sub('有效确权申请'), cfm, sub('审核当次依据与存证'), basis,
               sub('原始核心资料与当前资料'), table(['项目', '原始核心资料', '当前资料'], cmp_rows))

    up = [doc('外采合同', 'PC-2026-0620', [('采购主体', '企业甲（演示）'), ('供应商', '示例车企 S（演示）'), ('日期', '2026-06-20'), ('金额', '6,480,000.00 CNY'), ('车辆', '12 辆'), ('交货', '2026-07-08')]),
          doc('外采发票', 'PI-2026-0705', [('日期', '2026-07-05'), ('金额', '6,480,000.00 CNY'), ('所属合同', 'PC-2026-0620')]),
          doc('实际付款', '2026-07-10', [('付款方 → 收款方', '企业甲（演示）→ 示例车企 S（演示）'), ('原始整笔', '6,480,000.00 CNY'), ('已有美元值', '900,000.00 USD<small> · 汇率 7.2000 · 2026-07-10</small>'), ('流水号', last4('TX20263307')), ('银行账号', last4('6217002310088203'))])]
    mid = [doc('主合同', 'SC-2026-0715', [('买卖双方', '企业甲（演示）→ 示例买方 K（演示）'), ('日期', '2026-07-05'), ('金额', '3,672,500.00 AED'), ('价格条款', 'CIF 杰贝阿里'), ('付款条件', 'T/T 180 天'), ('关联', '主发票 1 张 · 车辆 12 辆 · 提单 2 份 · 保单 1 张')]),
           doc('主发票', 'INV-2026-0731', [('所属合同', 'SC-2026-0715'), ('日期', '2026-07-31'), ('金额', '3,672,500.00 AED')])]
    down = [doc('外销合同 · 批售', 'DS-2026-0918', [('销售主体', '示例买方 K（演示）'), ('客户', '示例经销商 R（演示）'), ('日期', '2026-09-18'), ('金额', '1,150,000.00 USD'), ('车辆', '12 辆')]),
            doc('出库', '2026-09-25', [('车辆', '8 辆 · 提单 SHAJEA2608001 所载'), ('出库单', 'OUT-2026-0925')]),
            doc('实际收款', '2026-10-20', [('付款方 → 收款方', '示例经销商 R（演示）→ 示例买方 K（演示）'), ('原始整笔', '690,000.00 USD'), ('流水号', last4('TX20268812')), ('银行账号', last4('AE070331234567890123456'))])]
    flow = ('<div class="flow3">'
            f'<div class="fcol"><h4>上游采购与付款 {tag("上游", "neutral")}</h4>{"".join(up)}</div>'
            f'<div class="fcol"><h4>本笔应收：主合同与主发票 {tag("本笔", "info")}</h4>{"".join(mid)}</div>'
            f'<div class="fcol"><h4>下游销售与收款 {tag("下游", "neutral")}</h4>{"".join(down)}</div></div>')
    p3 = panel(sub('合同、发票与上下游交易'), flow)

    rk = ('<div class="ctiles c4">'
          '<div class="kv"><span>美元已收</span><b>600,000.00<small>USD</small></b></div>'
          '<div class="kv"><span>美元待收</span><b>400,000.00<small>USD</small></b></div>'
          '<div class="kv"><span>回款比率</span><b>60.00%</b></div>'
          '<div class="kv"><span>回款结论</span><b>部分回款<small>适用 2026-12-08</small></b></div></div>')
    pay = table(['收款日期', '付款方', '收款方', '原币整笔', '计入本笔', '折算', '流水号', '银行账号'],
                [('2026-10-30', '示例买方 K（演示）', '企业甲（演示）', '2,203,500.00 AED', '2,203,500.00 AED', '600,000.00 USD<small>汇率 3.6725 · 生效 2026-10-30</small>', last4('TX20261030'), last4('AE460260001014523678901')),
                 ('2026-12-05', '示例买方 K（演示）', '企业甲（演示）', '900,000.00 AED<small>共享收款，关联 2 笔应收</small>', '暂计 450,000.00 AED<small>暂计，待来源确认</small>', '尚无美元结果', last4('TX20261205'), last4('AE460260001014523678901'))],
                num=(3, 4, 5))
    p4 = panel(sub('本笔应收回款', '计入汇总 2,653,500.00 AED（含暂计 450,000.00 AED）'), rk, pay)

    bf = [('主合同.pdf', '合同 · ' + 'SC-2026-0715' + ' · 企业甲（演示）提供 · 2026-08-10', '0x1d7e…c840', file_act('btn')),
          ('主发票.pdf', '发票 · ' + 'INV-2026-0731' + ' · 企业甲（演示）提供 · 2026-08-10', '0x88a2…f017', file_act('btn')),
          ('收款凭证_2026-10-30.pdf', '收付款凭证 · 2026-10-30 收款 · 企业甲（演示）提供 · 2026-11-02', '0x5b04…9e21', file_act('btn')),
          ('确权申请书.pdf', '确权申请文件 · ' + last4('CA-2026-000821') + ' · 企业甲（演示）提供 · 2026-08-10', '', file_act('btn')),
          ('审核当次依据清单', '审核当次依据文件 · ' + last4('CA-2026-000821') + ' · 资产可信平台运营提供 · 2026-08-20', '0xd4e8…c210', '<span class="muted">无原件</span>'),
          ('提单_SHAJEA2608001.pdf', '提单 · 应收关联 · 示例航运（演示）出具，企业甲（演示）提供 · 2026-08-05', '0x3f61…b7d2', file_act('view', '#/file-view-bl')),
          ('清关单_CD-2026-0916.pdf', '清关单 · 示例买方 K（演示）提供 · 2026-09-17', '0x7cc9…10ab', file_act('btn')),
          ('保单_POL-2026-0802.pdf', '保单 · 企业甲（演示）提供 · 2026-08-02', '0xa2f5…6e93', file_act('btn'))]
    global ASSET_FILES
    ASSET_FILES = sec('asset-files', 'B3 · ASSET FILES', '底层资产业务文件', got(SYNC_OK),
                      panel('<div class="flist">' + ''.join(frow(n, m, h, a) for n, m, h, a in bf) + '</div>'))
    return sec('asset', 'B1 · TRUSTED ASSET', '底层可信资产', got(SYNC_OK), p1 + p2 + p3 + p4)

def sec_industry():
    # 履约以每辆车（VIN）为单位：来源按 VIN 生成物流记录，当前物流节点取该车最新一条（资产可信平台 M5 车辆履约）。
    # 同一笔代币的车辆可能分属不同提单、进度不同，因此逐车展示当前物流节点，展开看该车的履约记录，不合成一条整批进度。
    nodes_bl1 = [('外采交货', '2026-07-08', '外采合同 PC-2026-0620'), ('初始装船', '2026-08-03', '提单 SHAJEA2608001 · 上海'),
                 ('转运', '2026-08-21', '新加坡'), ('到港', '2026-09-12', '杰贝阿里 · 履约记录'), ('清关', '2026-09-16', '清关单 CD-2026-0916'),
                 ('入库', '2026-09-17', '入库单'), ('外销出库', '2026-09-25', '出库单 OUT-2026-0925')]
    nodes_bl2 = [('外采交货', '2026-07-08', '外采合同 PC-2026-0620'), ('初始装船', '2026-08-03', '提单 SHAJEA2608002 · 上海'),
                 ('到港', '2026-09-20', '杰贝阿里 · 履约记录')]
    out_cur = ('已外销出库', '出库单 OUT-2026-0925 · 2026-09-25', '不在库', '库存记录 · 2026-12-09')
    arr_cur = ('已到港', '履约记录 · 2026-09-20', '不在库', '库存记录 · 2026-12-09')
    vehicles = [('LSVAU2180N2180417', '示例品牌 M7（演示）', '珍珠白', 'SHAJEA2608001', nodes_bl1, out_cur),
                ('LSVAU2180N2180418', '示例品牌 M7（演示）', '曜石黑', 'SHAJEA2608001', nodes_bl1, out_cur),
                ('LSVAU2180N2180419', '示例品牌 M7（演示）', '星河灰', 'SHAJEA2608001', nodes_bl1, out_cur),
                ('LSVAU2180N2180526', '示例品牌 M5（演示）', '珍珠白', 'SHAJEA2608002', nodes_bl2, arr_cur)]
    head = ''.join((f'<th class="n">{x}</th>' if i in (3, 4, 5) else f'<th>{x}</th>')
                   for i, x in enumerate(['VIN', '品牌车型', '外饰颜色', '外采价', '主发票价', '外销价', '提单', '当前物流节点', '']))
    rows = []
    for i, (vin, model, color, blno, nodes, (node, node_by, stock, stock_by)) in enumerate(vehicles):
        opened = i == 0
        tl = '<ol class="tl">' + ''.join(f'<li><b>{x}</b>{y}<span>{z}</span></li>' for x, y, z in nodes) + '</ol>'
        cur = fgrid(f('当前物流节点', f'{node}<small>依据：{node_by}</small>'), f('在库情况', f'{stock}<small>依据：{stock_by}</small>'), cols='')
        kind = 'ok' if node == '已外销出库' else 'info'
        exp = 'true' if opened else 'false'
        hid = '' if opened else ' hidden'
        rows.append(f'<tr class="vr"><td>{vin}</td><td>{model}</td><td>{color}</td>'
                    '<td class="n">540,000.00 CNY</td><td class="n">306,041.67 AED</td><td class="n">95,833.33 USD</td>'
                    f'<td>{blno}</td><td>{tag(node, kind)}</td>'
                    f'<td><button class="vx-t" type="button" aria-expanded="{exp}">履约记录{CHEV}</button></td></tr>'
                    f'<tr class="vx"{hid}><td colspan="9"><div class="vx-b">{tl}{cur}</div></td></tr>')
    veh = f'<div class="tbl-x" tabindex="0"><table class="ltable vtable"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    p1 = panel(sub('车辆、价格与履约', '12 辆',
                   '<button class="pill" type="button" style="margin-left:auto;height:32px;font-size:13px">显示全部 12 辆</button>'), veh)
    p2 = ''

    def bl(no, n_veh, cont, status, kind, arrive, eta, upd, ship_dyn, box_dyn):
        head = (f'<div class="bl-h"><b>提单</b><span class="mono">{no}</span><span class="hist">示例航运（演示）· DEMO STAR / 026W · {n_veh} 辆 · 集装箱 {cont} 个</span>'
                f'{tag(status, kind)}</div>')
        info = fgrid(f('发货人 → 收货人', '企业甲（演示）→ 示例买方 K（演示）'), f('装货港 → 卸货港', '上海 → 杰贝阿里'), f('装船日期', '2026-08-03'),
                     f('关联单据', ('清关单 CD-2026-0916 · ' if no == 'SHAJEA2608001' else '') + '保单 POL-2026-0802'), cols='c4')
        v = [f('航程状态', status)]
        if arrive:
            v.append(f('到港日期', arrive))
        if eta:
            v.append(f('预计到港日期', eta))
        v.append(f('跟踪数据更新时间', upd))
        voy = f'<div class="voy">{"".join(v)}</div>'
        dyn = ''
        if ship_dyn:
            dyn = ('<div class="dyn"><div><h5>船舶航程动态</h5>' + table(['时间', '地点', '动态'], ship_dyn)
                   + '</div><div><h5>集装箱航程动态</h5>' + table(['集装箱号', '时间', '地点', '动态'], box_dyn) + '</div></div>')
        return f'<div class="bl">{head}{info}{voy}{dyn}</div>'
    b1 = bl('SHAJEA2608001', 8, 3, '已到港', 'ok', '2026-09-12', '2026-09-10', '2026-12-06 08:00（UTC）',
            [('2026-08-03 22:10（UTC+08:00）', '上海', '离港'), ('2026-08-21 06:40（UTC+08:00）', '新加坡', '靠港中转'), ('2026-09-12 13:25（UTC+04:00）', '杰贝阿里', '抵港')],
            [('DEMU2041187', '2026-09-12 18:00（UTC+04:00）', '杰贝阿里', '卸船'), ('DEMU2041192', '2026-09-12 18:30（UTC+04:00）', '杰贝阿里', '卸船'), ('DEMU2041205', '2026-09-13 09:10（UTC+04:00）', '杰贝阿里', '提柜')])
    b2 = bl('SHAJEA2608002', 4, 1, '无跟踪数据', 'neutral', '', '', '2026-12-06 08:00（UTC）', [], [])
    p3 = panel(sub('提单航程与到港'), b1, b2)

    cd = fgrid(f('清关单', 'CD-2026-0916'), f('清关日期', '2026-09-16'), f('进口主体', '示例买方 K（演示）'), f('关联提单', 'SHAJEA2608001'), cols='c4')
    pol = fgrid(f('保单', 'POL-2026-0802'), f('保单日期', '2026-08-02'), f('保险公司', '示例保险（演示）'), f('投保人／被保险人', '企业甲（演示）／企业甲（演示）'),
                f('保险金额', '4,039,700.00 AED<small>已有美元金额 1,100,000.00 USD</small>'), f('覆盖率', '110%'), f('逐车保险金额', '91,666.67 USD／辆'),
                f('关联', '提单 2 份 · 车辆 12 辆'), cols='c4')
    p4 = panel(sub('清关单'), cd, sub('保单'), pol)
    return sec('industry', 'B2 · BUSINESS DATA', '业务资料', '汽车跨境贸易 · ' + got(SYNC_OK), p1 + p2 + p3 + p4)

def sec_pledge(fail=False):
    adm = fgrid(f('当前准入', '已通过<small>第 2 次提交 · 结论 2026-10-08 16:00（UTC+08:00）</small>'),
                f('第 1 次提交', '已退回<small>2026-09-25 11:30（UTC+08:00）· 原因：托管确认函待补充</small>'),
                f('当前融资质押结果', '有<small>核实 2026-12-10 08:30（UTC+08:00）</small>'),
                f('核实范围', '示例借贷平台（演示）· 本币相关 2 个项目及全部质押记录'), cols='c4')
    p0 = panel(sub('准入与当前融资占用'), adm)
    if fail:
        recs = panel(state_box('质押记录暂时无法取得', acts=retry('token-repair')))
        return sec('pledge', '', '', '', p0 + recs, bare=True)

    def pcard(no, tags, fields, proj):
        return (f'<div class="pcard"><div class="pc-h"><b class="mono">{last4(no)}</b><span class="tags">{tags}</span></div>'
                f'{fgrid(*fields, cols="c4")}{proj}</div>')

    def project(name, pid, ent, ent_href, state, end, contracts):
        items = [f('实际融资企业', f'{ent}<small><a class="link" href="#/{ent_href}">企业融资月度统计 →</a></small>'), f('项目当前状态', state)]
        if end:
            items.append(f('项目结束结果', end))
        items += [fx('质押合约', contracts[0], 'contract'), fx('放款合约', contracts[1], 'contract'), fx('还款合约', contracts[2], 'contract')]
        return (f'<div class="proj"><div class="proj-h"><b>所属融资项目 · {name}</b><span class="hist">{last4(pid)}</span></div>'
                f'{fgrid(*items, cols="c4")}</div>')

    c1 = ('0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9', '0xDc64a140Aa3E981100a9becA4E685f962f0cF6C9', '0x5FC8d32690cc91D4c39d9d3abcBD16989F875707')
    r2 = pcard('PL-2026-000622', tag('已计入有效质押', 'ok') + tag('执行 明确成功', 'neutral'),
               [f('质押主体', '企业乙（演示）'), f('质押数量', '申请 500,000.000000 DEMO-A<small>成功 500,000.000000 DEMO-A</small>'),
                f('质押价值', '500,000.00 USD<small>计价时点 2026-12-10 08:30（UTC+08:00）</small>'),
                f('质押成功时间', '2026-11-22 10:15（UTC+08:00）'), fx('质押前地址', '0x9965507D1a55bcC2695C58ba16FB37d819B0A4dc')],
               project('示例融资项目 P2（演示）', 'PRJ-2026-1002', '企业丁（演示）', 'issuer-nonissuer-funder', '融资中', '', c1))
    r1 = pcard('PL-2026-000409', tag('已解押退回 · 不计入有效质押', 'neutral') + tag('执行 明确成功', 'neutral'),
               [f('质押主体', '企业甲（演示）'), f('质押数量', '申请 300,000.000000 DEMO-A<small>成功 300,000.000000 DEMO-A</small>'),
                f('已退回数量', '300,000.000000 DEMO-A'), f('质押成功时间', '2026-10-12 09:40（UTC+08:00）'),
                f('业务释放时间', '2026-11-18 17:00（UTC+08:00）'), f('转回成功时间', '2026-11-19 10:05（UTC+08:00）'),
                fx('质押前地址', '0x70997970C51812dc3A010C7d01b50e0d17dc79C8')],
               project('示例融资项目 P1（演示）', 'PRJ-2026-1001', '企业甲（演示）', 'issuer-funder', '已结清', '到期还清<small>2026-11-18 16:30（UTC+08:00）</small>', c1))
    p1 = panel(sub('质押记录'), r2, r1)
    return sec('pledge', '', '', '', p0 + p1, bare=True)

def sec_occupy_only():
    adm = fgrid(f('当前融资质押结果', '无<small>核实 2026-12-10 08:30（UTC+08:00）</small>'), f('核实范围', '示例借贷平台（演示）· 本币全部相关项目与记录'), cols='')
    return sec('pledge', '', '', '', panel(sub('当前融资占用'), adm), bare=True)

# ======================= 代币详情：页面 =======================
BACK = '<a class="back" data-token-back href="#/tokens">← 返回代币列表</a>'

G_FIN = got(SYNC_OK)

def g_token(funder, burned=False, fail=False, stale=False):
    body = sec_identity(funder, burned) + sec_issue(funder, burned) + sec_hold(funder, burned, fail) + sec_value(funder, burned, stale)
    if funder:
        body += sec_files(True, burned)
    return grp('g-token', 'A · TOKEN', '代币信息', '身份与发行 · ' + got(SYNC_OK), body)

def detail(sid, funder, top='', fail=False, stale=False):
    body = [BACK, top, thead(funder, stale_val=stale), seg(sid, funder), g_token(funder, fail=fail, stale=stale)]
    if funder:
        asset = sec_asset()
        body += [grp('g-asset', 'B · UNDERLYING ASSET', '底层资产', '', asset + sec_industry() + ASSET_FILES),
                 grp('g-fin', 'C · FINANCING', '融资', G_FIN, sec_pledge(fail=fail))]
    else:
        body.append(sec_locked())
    return '<div class="wrap page">' + ''.join(body) + '</div>'

S.append(screen('token', '代币详情', '默认 · 公众', detail('token', False), connect='token-connect'))
S.append(screen('token-funder', '代币详情', '已连接 · 可查看全部', detail('token-funder', True), wallet=WALLET, wallet_panel='token-wallet'))
revert = (f'<div class="revert" role="status">{ic("i-alert")}<span><b>暂时无法确认可查看的内容，现在仅显示公开内容。</b>'
          f'身份资料最近成功取得 {SYNC_OLD}{TZ8}。</span><a class="pill" href="#/token-wallet-stale">查看当前身份</a></div>')
S.append(screen('token-revert', '代币详情', '暂时无法确认可查看的内容 · 仅显示公开内容',
                detail('token-revert', False, top=revert).replace('href="#/token-connect"', 'href="#/token-wallet-stale"').replace('>连接钱包</a>', '>查看当前身份</a>'),
                wallet=WALLET, wallet_panel='token-wallet-stale'))
# 公开及完整画面共用同一对象。演示身份只在本屏切换已生成的静态片段。
def paired(sid, title, public, full):
    body = (f'<div data-reading>{public}</div><template data-public-view>{public}</template>'
            f'<template data-full-view>{full}</template>')
    S.append(screen(sid, '代币详情', title, body, connect='token-connect'))

def value_retry(target):
    return f'<div class="stale"><b>单位价值与代币价值未更新</b>{retry(target)}</div>'

S.append(screen('token-fail', '代币详情', 'A · 持有与质押暂时无法取得，单位价值与代币价值未更新',
                detail('token-fail', True, top=value_retry('token-repair'), fail=True, stale=True),
                wallet=WALLET, wallet_panel='token-wallet'))
S.append(screen('token-repair', '代币详情', 'A · 持有与质押恢复，单位价值与代币价值未更新',
                detail('token-repair', True, top=value_retry('token-funder'), stale=True),
                wallet=WALLET, wallet_panel='token-wallet'))
paired('token-stale', 'A · 单位价值与代币价值未更新',
       detail('token-stale', False, top=value_retry('token'), stale=True),
       detail('token-stale', True, top=value_retry('token'), stale=True))

def burned_detail(funder):
    body = [BACK, thead(funder, burned=True), seg('token-burned', funder, asset_files=False), g_token(funder, burned=True)]
    if funder:
        body += [grp('g-asset', 'B · UNDERLYING ASSET', '底层资产', '', sec_asset(burned=True)),
                 grp('g-fin', 'C · FINANCING', '融资', got(SYNC_OK), sec_occupy_only())]
    else:
        body.append(sec_locked())
    return '<div class="wrap page">' + ''.join(body) + '</div>'

paired('token-burned', 'G · 全部销毁 · 公众与资金方', burned_detail(False), burned_detail(True))

# 其余十枚没有 A、G 的完整明细样本。只复用列表已有的公开字段，不借用其他代币的凭据、单位价值或持有记录。
def summary(t, fail):
    s, iss, net, _, _, _, burn, std, slot, tid, minted = t
    q, v, vt, bt = metrics(t, fail)
    if 'valid' in fail:
        vt = na('有效性暂时无法取得')
    identity = [f('代币符号', 'DEMO-' + s), f('代币标准', std)]
    if slot:
        identity.append(f('资产槽位', slot))
    identity += [f('链上代币 ID', tid), f('成功铸造时间', minted + TZ8)]
    stats = [f('未销毁数量', q)]
    if v:
        stats.append(f('代币价值', v))
    action = retry(token_href(s, set())) if fail - {'val'} else ''
    return (f'<div class="wrap page">{BACK}<section class="thead"><div class="th-id">{coin(burn, "xl")}'
            f'<div><div class="th-title"><h1>示例应收代币 {s}</h1>{vt}{bt}</div>'
            f'<p class="t-sub">{net_ic(net)}{net}</p><p class="th-iss">原发行企业　{issuer_link(iss)}</p></div></div>'
            f'{fgrid(*stats)}</section>'
            + grp('g-token', 'A · TOKEN', '代币信息', got(SYNC_OK), panel(fgrid(*identity, cols="c3"), action)) + '</div>')

for t in TOKENS:
    key = t[0]
    if key in ('A', 'G'):
        continue
    for fail in [set()] + ([PARTIAL[key]] if key in PARTIAL else []):
        title = key + (' · 单项缺失或读取失败' if fail else ' · 公开字段')
        S.append(screen(token_href(key, fail), '代币详情 · 样本摘要', title, summary(t, fail), connect='token-connect'))

S.append(screen('token-missing', '代币详情', '代币不可读（不存在或未纳入披露）',
                '<div class="wrap page"><div class="page-head"><div><h1>代币</h1></div></div>'
                + state_box('无法阅读该代币', '该代币不存在或未纳入披露。', '<a class="pill" data-token-back href="#/tokens">返回代币列表</a>') + '</div>'))

# ======================= 底层资产业务文件原文（提单） =======================
bl_side = ('<aside class="v-side" aria-label="文件信息"><div class="fgrid">'
           + f('文件类别', '提单') + f('文件名称', '提单_SHAJEA2608001.pdf') + f('所属业务对象', f'应收 {last4("RCV-2026-000588")} · 示例应收代币 A')
           + f('提供企业或机构', '企业甲（演示）· 原发行企业') + f('提供时间', '2026-08-05（UTC+08:00）') + fm('文件哈希', '0x3f61a9d0c27e84b51f6d3a02e9c8b7f45d1a6e30c9b28f7d4e15a0c6b3f9b7d2')
           + '</div></aside>')
pages_ = ''.join('<div class="v-page">' + ('<h3>BILL OF LADING（演示）</h3>' if i == 0 else '')
                 + ''.join(f'<i class="{c}"></i>' for c in ['', 'm', '', 's', '', 'm', '', '', 's', 'm', '', 's'])
                 + f'<span class="pno">第 {i + 1} / 2 页</span></div>' for i in range(2))
S.append(screen('file-view-bl', '代币详情 · 文件预览与下载', '底层资产业务文件 · 提单原文预览 · 可下载原件',
                '<div class="viewer" role="dialog" aria-modal="true" aria-label="文件预览" tabindex="-1"><div class="v-bar">' + ic('i-file')
                + f'<div class="v-title"><b>提单_SHAJEA2608001.pdf</b><span>示例应收代币 A · 底层资产业务文件</span></div>'
                + f'<button class="pill" type="button">{ic("i-download")}下载</button><a class="pill v-close" href="#/token-funder">关闭</a></div>'
                + f'<div class="v-body"><div class="v-doc" aria-label="文件原文（演示）">{pages_}</div>{bl_side}</div></div>',
                wallet=WALLET, wallet_panel='token-wallet', bg='token-funder', close='token-funder'))

# ======================= 从代币详情连接钱包、当前钱包（复制公共框架画面） =======================
FRAME = (SHARED / '公共框架.html').read_text(encoding='utf-8')
LOGIN = ('connect', 'connect-wallet', 'connect-verify', 'connect-ok', 'connect-cancel',
         'connect-refused', 'connect-fail', 'connect-locked', 'connect-launch', 'sign-fail')
PANELS = ('wallet', 'wallet-stale', 'wallet-nomatch')
LINKS = {'home-limited': 'token', 'home': 'token', 'home-funder': 'token-funder', 'home-revert': 'token-revert'}
LINKS.update({name: 'token-' + name for name in LOGIN + PANELS})

def clone(src, group):
    m = re.search(r'(<div class="screen" data-screen="%s"[^>]*>)(.*?)</div><!--/screen-->' % re.escape(src), FRAME, re.S)
    tag_, body = m.group(1), m.group(2)
    tag_ = re.sub(r'data-(screen|bg|close|wallet-panel|connect)="([^"]+)"', lambda x: f'data-{x.group(1)}="{LINKS.get(x.group(2), x.group(2))}"', tag_)
    tag_ = tag_.replace('data-nav="home"', 'data-nav="tokens"')
    tag_ = re.sub(r'data-group="[^"]*"', f'data-group="{group}"', tag_)
    body = re.sub(r'href="#/([^"]+)"', lambda x: f'href="#/{LINKS.get(x.group(1), x.group(1))}"', body)
    if src == 'wallet-nomatch':
        tag_ = tag_.replace('data-wallet-panel="token"', 'data-wallet-panel="token-wallet-nomatch"')
    return tag_ + body + '</div><!--/screen-->'

for s in LOGIN:
    S.append(clone(s, '代币详情 · 连接钱包'))
for s in PANELS:
    S.append(clone(s, '代币详情 · 当前钱包'))

OUT.write_text('\n'.join(S) + '\n', encoding='utf-8')
print(f'{OUT.name}：{sum(x.count(chr(60) + "div class=" + chr(34) + "screen" + chr(34)) for x in S)} 屏')
