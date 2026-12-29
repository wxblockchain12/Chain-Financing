// P3-only navigation between static samples. Shared site.js owns the catalogue,
// language, wallet steps, view mode, scrolling batches and section navigation.
window.addEventListener('DOMContentLoaded', () => {
  const current = () => document.querySelector('.screen.on[data-nav="tokens"]');
  const id = s => s.dataset.screen.replace(/^zh\//, '');
  const lang = s => s.lang ? 'zh/' : '';
  const screen = key => document.querySelector('.screen[data-screen="' + key + '"]');
  const who = () => new URLSearchParams(location.search).get('who') || 'public';
  const dropdowns = s => Array.from(s.querySelectorAll('[data-filter]'));
  const selected = d => d.querySelector('[aria-selected="true"]');
  const selection = s => dropdowns(s).map(d => selected(d).dataset.ids);
  const linked = (s, key) => '#/' + lang(s) + key;
  const detailOf = (key, role) => {
    if (!['token', 'token-funder', 'token-revert', 'token-fail', 'token-repair'].includes(key)) return key;
    if (['token-fail', 'token-repair'].includes(key)) return role === 'funder' ? key : 'token-stale';
    return DISC_DEMO.variants.token[role] || 'token';
  };
  DISC_DEMO.panels['P3-代币详情'].nomatch = 'token-wallet-nomatch';
  // The signature result is a static review step, never a simulated wallet event.
  DISC_DEMO.flow.unshift('token-connect-verify', 'token-connect-ok');

  function toggle(d, open) {
    d.classList.toggle('open', open);
    d.querySelector('.dd-btn').setAttribute('aria-expanded', String(open));
    d.querySelector('.ddm').hidden = !open;
    const input = d.querySelector('input');
    if (input) {
      input.value = '';
      input.dispatchEvent(new Event('input', { bubbles: true }));
      if (open) input.focus();
    }
  }
  function choose(d, option) {
    selected(d).setAttribute('aria-selected', 'false');
    option.setAttribute('aria-selected', 'true');
    d.querySelector('b').replaceChildren(option.firstElementChild.cloneNode(true));
  }
  // On a return from a single-item retry only swap that sample's row and card.
  const partialSamples = new Map();
  function restoreSamples(s, recovered) {
    if (id(s) !== 'tokens-partial') return;
    if (!partialSamples.has(s)) partialSamples.set(s, s.querySelector('.p3-list').cloneNode(true));
    const original = partialSamples.get(s);
    const normal = screen(lang(s) + 'tokens');
    for (const key of 'ABC') {
      const from = recovered.includes(key) ? normal : original;
      for (const type of ['tr', 'article']) {
        const selector = type + '[data-token="' + key + '"]';
        s.querySelector(selector).replaceWith(from.querySelector(selector).cloneNode(true));
      }
    }
    const from = recovered.includes('B') ? normal : original;
    const options = '[data-filter="valid"] [role="option"]';
    const ids = from.querySelectorAll(options);
    s.querySelectorAll(options).forEach((opt, i) => opt.dataset.ids = ids[i].dataset.ids);
    s.dataset.recovered = recovered;
  }
  function applyList(s, snapshot) {
    const menus = dropdowns(s);
    if (!menus.length) return;
    if (snapshot) menus.forEach((d, i) => choose(d, d.querySelectorAll('[role="option"]')[snapshot.filters[i] || 0]));
    const filters = selection(s).filter(Boolean);
    const matched = item => filters.every(set => set.includes(item.dataset.token));
    const matches = Array.from(s.querySelectorAll('.tt [data-token]')).filter(matched);
    const count = matches.length;
    const loader = s.querySelector('[data-autoload]');
    const error = s.querySelector('.ld.fail');
    const more = count > 9 && !snapshot?.loaded && (loader || error);
    const shown = new Set(matches.slice(0, more ? 9 : count).map(row => row.dataset.token));
    s.querySelectorAll('[data-token]').forEach(item => {
      item.hidden = !shown.has(item.dataset.token);
      item.toggleAttribute('data-more', !!loader && item.hidden && matched(item));
    });
    if (loader) {
      loader.hidden = !more;
      if (more && loader.dataset.loading) {
        // The shared observer is one-shot. Reuse the already loaded batch.
        loader.hidden = true;
        s.querySelectorAll('[data-more]').forEach(item => item.hidden = false);
      }
    }
    if (error) error.hidden = !more;
    const end = s.querySelector('.ld-end');
    end.hidden = !count || !!(loader && !loader.hidden || error && !error.hidden);
    end.querySelector('[data-count]').textContent = lang(s) ? '共 ' + count + ' 枚' : count + (count === 1 ? ' token' : ' tokens');
    s.querySelector('.fbar .clear').hidden = !filters.length || !count;
    s.querySelector('.empty').hidden = count !== 0;
    s.querySelector('.ttable').hidden = !count;
    s.querySelector('.tv-cards').hidden = !count;
    s.querySelector('.ttable').scrollLeft = snapshot?.x || 0;
    const retry = s.querySelector('.page-head [data-retry]');
    if (retry) retry.hidden = !matches.some(row => row.querySelector('.na,.p3-old'));
  }
  function save(s) {
    return {
      key: id(s), y: scrollY, x: s.querySelector('.ttable')?.scrollLeft,
      filters: dropdowns(s).map(d => Array.from(d.querySelectorAll('[role="option"]')).indexOf(selected(d))),
      loaded: s.querySelectorAll('.tt [data-token]:not([hidden])').length > 9,
      recovered: s.dataset.recovered || '',
      vehicles: Array.from(s.querySelectorAll('.vx-t')).map(b => b.getAttribute('aria-expanded'))
    };
  }
  function showReading(s) {
    const slot = s.querySelector('[data-reading]');
    if (slot) {
      const view = who() === 'funder' ? 'full' : 'public';
      if (view !== slot.dataset.view) {
        slot.replaceChildren(s.querySelector('[data-' + view + '-view]').content.cloneNode(true));
        slot.dataset.view = view;
      }
      slot.querySelector('.revert')?.remove();
      if (who() === 'stale') {
        const notice = screen(lang(s) + 'token-revert').querySelector('.revert').cloneNode(true);
        notice.querySelector('a').setAttribute('data-wallet-btn', '');
        slot.querySelector('.back').after(notice);
      }
    }
    const lock = s.querySelector('.lock-panel a');
    if (lock) {
      const signed = who() !== 'public';
      lock.toggleAttribute('data-wallet-btn', signed);
      lock.textContent = signed ? (lang(s) ? '查看当前身份' : 'View current identity') : (lang(s) ? '连接钱包' : 'Connect wallet');
    }
    const back = s.querySelector('[data-token-back]');
    if (back && !history.state?.fromHome) back.href = linked(s, originList?.key || 'tokens');
  }

  let originList, overlay, restore, targetSection, keepStale;
  const defaults = new Map();
  document.querySelectorAll('.p3-list').forEach(page => {
    const s = page.closest('.screen');
    defaults.set(s, save(s));
  });

  // Preserve only reading positions in this browser's navigation entries.
  // The offline review file has no P1/P2 destinations.
  const nav = window.navigation;
  let sourcePage;
  function rememberExit(s, a) {
    if (!nav?.currentEntry || !a?.getAttribute('href')?.startsWith('../') || document.querySelector('.out-toast')) return;
    const position = save(s);
    const project = a.closest('.proj');
    const index = Array.from(s.querySelectorAll('.proj')).indexOf(project);
    nav.updateCurrentEntry({state: {tokenView: {position, originList, sourcePage, index}}});
  }
  function resumeEntry() {
    const s = current();
    if (!s || !nav?.currentEntry) return;
    const prev = nav.entries()[nav.currentEntry.index - 1];
    const prior = prev?.url && new URL(prev.url);
    // English default pages can have no hash. Identify those by the build's file map.
    const matchesPage = key => prior && DISC_ROUTES[key] &&
      new URL(DISC_ROUTES[key], location.href).pathname === prior.pathname;
    const route = prior?.hash.split('/').pop() || ['home', 'issuers'].find(matchesPage);
    let saved = nav.currentEntry.getState()?.tokenView;
    if (!saved && prior && id(s) === 'token-funder' && route === 'issuer-nonissuer-funder') {
      const from = nav.entries()[prev.index - 1]?.getState()?.tokenView;
      if (from?.index >= 0) saved = from;
    }
    if (saved && saved.position.key === id(s)) {
      originList = saved.originList;
      sourcePage = saved.sourcePage;
      restore = saved.position;
      if (saved.index >= 0) window.addEventListener('load', () => {
        if (current() === s) s.querySelectorAll('.proj')[saved.index]?.scrollIntoView({block:'center'});
      }, {once:true});
    } else if ((id(s).startsWith('tokens') || history.state?.fromHome) && matchesPage(route)) {
      sourcePage = {key:prev.key, route, role:prior.searchParams.get('who') || 'public', zh:prior.hash.startsWith('#/zh/')};
    }
  }
  function sourceBack(s) {
    if (!sourcePage || history.state?.fromHome || !s.querySelector('.p3-list')) return;
    const key = sourcePage.route;
    const back = s.querySelector('.back') || document.createElement('a');
    back.className = 'back';
    back.dataset.origin = sourcePage.key;
    back.href = DISC_ROUTES[key] + linked(s, key);
    back.textContent = lang(s) ? '← 返回' : '← Back';
    if (!back.isConnected) s.querySelector('.p3-list').prepend(back);
  }

  // Preserve the actual token or list behind the shared wallet and file screens.
  const backgrounds = new Map();
  function showOverlay(dialog) {
    // The shared framework owns wallet backgrounds and restricted file views.
    if (dialog.querySelector('.wpop') || ['file-revoked', 'file-locked'].includes(id(dialog))) return;
    const notice = dialog.hasAttribute('data-notice');
    const bg = notice ? dialog : dialog.querySelector('.bg');
    if (!bg) return;
    if (!backgrounds.has(bg)) backgrounds.set(bg, Array.from(bg.children).filter(n => !n.matches('.revert-wrap')));
    const source = overlay && screen(lang(dialog) + overlay.key);
    if (source) showReading(source);
    const content = source ? Array.from(source.children).filter(n => !n.matches('[data-p3-assets],template')).map(n => n.cloneNode(true)) : backgrounds.get(bg);
    if (notice) {
      dialog.querySelectorAll(':scope > :not(.revert-wrap)').forEach(n => n.remove());
      dialog.append(...content);
    } else bg.replaceChildren(...content);
  }

  function update() {
    const s = current();
    if (!s) return;
    const key = id(s);
    if (keepStale) {
      keepStale = false;
      location.replace(linked(s, 'token-stale'));
      return;
    }

    if (s.dataset.bg || s.hasAttribute('data-notice')) return showOverlay(s);
    if (overlay) {
      const dest = detailOf(overlay.key, who());
      restore = {...overlay, key: dest};
      overlay = null;
      if (dest !== key) {
        location.replace(linked(s, dest));
        return;
      }
    }
    if (who() !== 'funder' && ['token-fail','token-repair','token-funder'].includes(key)) {
      location.replace(linked(s, detailOf(key, who())));
      return;
    }
    if (originList && key === originList.key && !restore) restore = originList;
    const state = restore?.key === key ? restore : null;
    restore = null;
    showReading(s);
    if (s.querySelector('.p3-list')) {
      sourceBack(s);
      originList = null;
      restoreSamples(s, state?.recovered || '');
      applyList(s, state || defaults.get(s));
      if (state) {
        s.removeAttribute('data-tview');
        dropdowns(s).forEach(d => toggle(d, false));
      } else {
        dropdowns(s).forEach(d => toggle(d, key === 'tokens-dd-' + d.dataset.filter));
        if (key === 'tokens-cards') s.dataset.tview = 'cards';
      }
    }
    if (state) {
      s.querySelectorAll('.vx-t').forEach((b, i) => {
        if (state.vehicles[i] && state.vehicles[i] !== b.getAttribute('aria-expanded')) b.click();
      });
      scrollTo(0, state.y);
      if (state.focus) s.querySelector(state.focus)?.focus({preventScroll: true});
    }
    if (targetSection) {
      s.querySelector('[data-sec="' + targetSection + '"]')?.scrollIntoView();
      targetSection = null;
    }
  }

  document.addEventListener('keydown', e => {
    const d = current()?.querySelector('.dd.open');
    if (!d || e.key !== 'Escape') return;
    toggle(d, false);
    d.querySelector('button').focus();
  });
  document.addEventListener('click', e => {
    const s = current();
    if (!s) return;
    const t = e.target;
    if (t.closest('[data-cat-go="token-connect-ok"]') && id(s) === 'token-connect-verify') return;
    if (t.closest('[data-cat-go],[data-cat-page],.nav a')) {
      if (id(s) === 'tokens' && t.closest('.nav a[data-nav="tokens"]')) {
        applyList(s, defaults.get(s));
        scrollTo(0,0);
      }
      originList = overlay = restore = null;
      return;
    }
    if (t.closest('[data-who-set]')) {
      keepStale = ['token-fail', 'token-repair'].includes(id(s)) && who() !== 'funder';
      if (!s.dataset.bg) showReading(s);
      if (s.querySelector('[data-reading]') && who() !== 'funder') scrollTo(0, 0);
      return;
    }
    if (t.closest('[data-lang-to]')) {
      if (!s.dataset.bg && !s.hasAttribute('data-notice')) restore = save(s);
      return;
    }
    if (s.dataset.bg) return;
    const button = t.closest('.dd-btn');
    const open = s.querySelector('.dd.open');
    if (open && !open.contains(t)) toggle(open, false);
    if (button) {
      const d = button.closest('.dd');
      toggle(d, d !== open);
      return;
    }
    const option = t.closest('[role="option"]');
    if (option || t.closest('.p3-list .clear')) {
      e.preventDefault();
      const d = option?.closest('.dd');
      if (option) {
        choose(d, option);
        toggle(d, false);
      } else dropdowns(s).forEach(menu => choose(menu, menu.querySelector('[role="option"]')));
      applyList(s);
      (d || dropdowns(s)[0]).querySelector('button').focus();
      return;
    }
    const row = t.closest('.tt tr[data-token]');
    if (row && !t.closest('a,button')) {
      e.stopImmediatePropagation();
      row.querySelector('.tt-name').click();
      return;
    }
    const a = t.closest('a');
    const returningHome = history.state?.fromHome && a?.matches('.back');
    if ((returningHome || a?.dataset.origin) && sourcePage && who() === sourcePage.role && !!lang(s) === sourcePage.zh) {
      e.preventDefault();
      nav.traverseTo(sourcePage.key);
      return;
    }
    rememberExit(s, a);
    if (t.closest('[data-wallet-btn],.lock-panel a') || a?.hash.match(/^#\/(zh\/)?file-view/)) {
      if (t.closest('a[data-wallet-btn]')) e.preventDefault();
      if (!s.hasAttribute('data-notice')) overlay = save(s);
    }
    if (a?.matches('.tc-cover,.tt-name')) {
      originList = save(s);
      originList.focus = '[data-token="' + a.closest('[data-token]').dataset.token + '"] .' + a.className;
    }
    if (a?.matches('[data-retry]')) {
      restore = save(s);
      restore.key = a.hash.split('/').pop();
      targetSection = a.closest('[data-sec]')?.dataset.sec;
      const item = { 'token-stale': 'A', 'token-b-partial': 'B', 'token-c-partial': 'C' }[id(s)];
      if (originList && item) originList.recovered += item;
    }
  }, true);

  resumeEntry();
  window.addEventListener('hashchange', update);
  window.addEventListener('pageshow', e => {
    if (e.persisted) {
      resumeEntry();
      update();
    }
  });
  update();
});
