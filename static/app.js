/* Presento frontend: talk to the local API, render the deck, download files.
   The shell is localized (i18n.js); the deck has its own language, which
   follows the shell unless the user picks one. */

const state = {
  shell: 'en',        // interface language: en | fr | ar
  deckLang: 'auto',   // deck language: auto (same as shell) | ar | en | fr
  theme: 'midnight',
  length: 'standard',
  deck: null,
  busy: false,
  messages: [],       // {role: 'user'|'deck'|'error', ...}
};

const $ = (sel, root = document) => root.querySelector(sel);
const messages = $('#messages');
const stage = $('#stage');
const stageTitle = $('#stageTitle');
const stageMeta = $('#stageMeta');
const topicInput = $('#topic');
const sendBtn = $('#send');

const t = (key, vars) => translate(state.shell, key, vars);
const cqw = (pt) => (pt / 960 * 100).toFixed(2) + 'cqw';   // slide is 960pt wide

/* ---------------- shell language ---------------- */

function applyShell(lang, { rerender = true } = {}) {
  if (!I18N[lang]) lang = 'en';
  state.shell = lang;
  document.documentElement.lang = lang;
  document.documentElement.dir = I18N[lang].dir;

  document.querySelectorAll('[data-i18n]').forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  document.querySelectorAll('[data-i18n-ph]').forEach((el) => {
    el.placeholder = t(el.dataset.i18nPh);
  });
  document.querySelectorAll('[data-i18n-label]').forEach((el) => {
    el.setAttribute('aria-label', t(el.dataset.i18nLabel));
    el.title = t(el.dataset.i18nLabel);
  });
  document.querySelectorAll('#shellLangs button').forEach((b) => {
    b.classList.toggle('on', b.dataset.shell === lang);
  });

  if (rerender) {
    renderMessages();
    renderStageMeta();
  }
}

$('#shellLangs').addEventListener('click', (e) => {
  const btn = e.target.closest('button[data-shell]');
  if (!btn || btn.dataset.shell === state.shell) return;
  applyShell(btn.dataset.shell);
});

/* ---------------- deck controls ---------------- */

function wireSeg(id, key, attr) {
  const seg = document.getElementById(id);
  seg.addEventListener('click', (e) => {
    const btn = e.target.closest('button[data-' + attr + ']');
    if (!btn) return;
    seg.querySelectorAll('button').forEach((b) => b.classList.remove('on'));
    btn.classList.add('on');
    state[key] = btn.dataset[attr];
    if (key === 'theme' && state.deck) {
      stage.querySelectorAll('.slide').forEach((s) => {
        s.className = s.className.replace(/theme-[a-z]+/, 'theme-' + state.theme);
      });
      state.deck.theme = state.theme;
    }
  });
}
wireSeg('langs', 'deckLang', 'lang');
wireSeg('themes', 'theme', 'theme');

$('#length').addEventListener('change', (e) => { state.length = e.target.value; });

topicInput.addEventListener('input', () => {
  topicInput.style.height = 'auto';
  topicInput.style.height = Math.min(topicInput.scrollHeight, 150) + 'px';
});

topicInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    $('#composer').requestSubmit();
  }
});

$('#composer').addEventListener('submit', (e) => {
  e.preventDefault();
  const topic = topicInput.value.trim();
  if (!topic || state.busy) return;
  generate(topic);
});

/* ---------------- chat ---------------- */

const EXAMPLES = [
  { topic: 'الطاقة المتجددة في المغرب', lang: 'ar' },
  { topic: 'La transformation numérique des PME', lang: 'fr' },
  { topic: 'How AI is changing education', lang: 'en' },
  { topic: 'أساسيات التغذية الصحية', lang: 'ar' },
];

function bubble(kind, content) {
  const div = document.createElement('div');
  div.className = 'bubble ' + kind;
  if (typeof content === 'string') div.textContent = content;
  else div.appendChild(content);
  return div;
}

function emptyState() {
  const wrap = document.createElement('div');
  wrap.className = 'empty';

  const h = document.createElement('h2');
  h.textContent = t('empty.heading');
  const p = document.createElement('p');
  p.textContent = t('empty.body');
  const chips = document.createElement('div');
  chips.className = 'chips';

  EXAMPLES.forEach((ex) => {
    const b = document.createElement('button');
    b.className = 'chip';
    b.type = 'button';
    b.textContent = ex.topic;
    b.addEventListener('click', () => {
      state.deckLang = ex.lang;
      document.querySelectorAll('#langs button').forEach((x) =>
        x.classList.toggle('on', x.dataset.lang === ex.lang));
      topicInput.value = ex.topic;
      $('#composer').requestSubmit();
    });
    chips.appendChild(b);
  });

  wrap.append(h, p, chips);
  return wrap;
}

function deckCard(deck) {
  const card = document.createElement('div');
  card.className = 'deck-card';

  const title = document.createElement('div');
  title.className = 'dc-title';
  title.textContent = deck.title;

  const meta = document.createElement('div');
  meta.className = 'dc-meta';
  const bits = [
    t('card.slides', { n: deck.slides.length }),
    deck.lang_name,
    deck.theme,
    deck.dir === 'rtl' ? t('dir.rtl') : t('dir.ltr'),
  ];
  bits.forEach((bit) => {
    const s = document.createElement('span');
    s.textContent = bit;
    meta.appendChild(s);
  });

  const actions = document.createElement('div');
  actions.className = 'dc-actions';
  const status = document.createElement('div');
  status.className = 'dc-status';

  const pptx = document.createElement('button');
  pptx.className = 'btn primary';
  pptx.textContent = t('btn.pptx');
  pptx.onclick = () => download('pptx', pptx, status);

  const pdf = document.createElement('button');
  pdf.className = 'btn';
  pdf.textContent = t('btn.pdf');
  pdf.onclick = () => download('pdf', pdf, status);

  actions.append(pptx, pdf);
  card.append(title, meta, actions, status);
  return card;
}

function renderMessages() {
  messages.innerHTML = '';
  if (!state.messages.length) {
    messages.appendChild(emptyState());
    return;
  }
  state.messages.forEach((m) => {
    if (m.role === 'user') {
      messages.appendChild(bubble('user', m.text));
    } else if (m.role === 'error') {
      messages.appendChild(bubble('error', t('error.generate', { msg: m.text })));
    } else if (m.role === 'deck') {
      messages.appendChild(bubble('agent', deckCard(m.deck)));
    } else if (m.role === 'pending') {
      const dots = document.createElement('div');
      dots.className = 'typing';
      dots.innerHTML = '<i></i><i></i><i></i>';
      messages.appendChild(bubble('agent', dots));
    }
  });
  messages.scrollTop = messages.scrollHeight;
}

/* ---------------- generation ---------------- */

async function generate(topic) {
  state.busy = true;
  sendBtn.disabled = true;
  topicInput.value = '';
  topicInput.style.height = 'auto';

  state.messages.push({ role: 'user', text: topic });
  state.messages.push({ role: 'pending' });
  renderMessages();

  const deckLang = state.deckLang === 'auto' ? state.shell : state.deckLang;

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic, lang: deckLang, theme: state.theme, length: state.length }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || 'request failed');

    state.messages.pop();                       // drop the pending bubble
    state.messages.push({ role: 'deck', deck: data.deck });
    state.deck = data.deck;
    renderMessages();
    renderDeck(data.deck);
  } catch (err) {
    state.messages.pop();
    state.messages.push({ role: 'error', text: err.message });
    renderMessages();
  } finally {
    state.busy = false;
    sendBtn.disabled = false;
  }
}

/* ---------------- preview ---------------- */

function slideEl(slide, deck) {
  const card = document.createElement('div');
  card.className = 'slide-card';

  const label = document.createElement('div');
  label.className = 'slide-label';
  label.textContent = slide.page || '';
  card.appendChild(label);

  const s = document.createElement('div');
  s.className = `slide slide-${slide.type} theme-${deck.theme}`;
  if (deck.lang === 'ar') s.classList.add('lang-ar');
  s.setAttribute('dir', deck.dir);

  const mx = (cls) => {
    const d = document.createElement('div');
    d.className = 'mx ' + cls;
    return d;
  };

  if (slide.type === 'title') {
    const bar = document.createElement('div');
    bar.className = 'bar';
    s.appendChild(bar);
    const k = mx('kicker'); k.textContent = slide.kicker || '';
    const h = mx('headline');
    const h2 = document.createElement('h2'); h2.textContent = slide.title;
    const tl = slide.title.length;
    h2.style.fontSize = cqw(tl <= 34 ? 42 : tl <= 52 ? 34 : tl <= 74 ? 28 : 24);
    h.appendChild(h2);
    const rule = mx('rule');
    const sub = mx('sub'); sub.textContent = slide.subtitle || '';
    const foot = mx('foot'); foot.textContent = slide.footer || '';
    s.append(k, h, rule, sub, foot);
  } else if (slide.type === 'content' || slide.type === 'agenda') {
    const head = mx('head');
    const sq = document.createElement('span'); sq.className = 'sq';
    const h3 = document.createElement('h3'); h3.textContent = slide.title;
    const tl = slide.title.length;
    if (slide.type === 'content') {
      h3.style.fontSize = cqw(tl <= 44 ? 28 : tl <= 64 ? 24 : 21);
    }
    head.append(sq, h3);
    const rule = mx('rule');
    s.append(head, rule);

    if (slide.type === 'content') {
      const ul = mx('');
      ul.classList.add('bullets');
      const n = slide.bullets.length;
      const pt = n <= 3 ? 24 : 20;
      const gap = n <= 3 ? 26 : 16;
      const blockH = n * (pt * 1.55 + gap) / 72;          // inches
      const topIn = Math.max(2.25, 4.4 - blockH / 2);
      ul.style.top = (topIn / 7.5 * 100).toFixed(2) + '%';
      ul.style.gap = (gap / 960 * 100).toFixed(2) + 'cqw';
      slide.bullets.forEach((b) => {
        const li = document.createElement('li');
        li.style.fontSize = cqw(pt);
        const dot = document.createElement('span'); dot.className = 'dot';
        const txt = document.createElement('span'); txt.textContent = b;
        li.append(dot, txt);
        ul.appendChild(li);
      });
      s.appendChild(ul);
      const num = mx('num'); num.classList.add('num'); num.textContent = slide.number || '';
      s.appendChild(num);
    } else {
      const items = slide.items || [];
      if (items.length > 4) s.classList.add('two-col');
      const ol = mx('');
      ol.style.top = '31%';
      const list = document.createElement('ol');
      const longest = Math.max(...items.map((x) => x.length));
      const aPt = (items.length > 4 && longest > 32) ? 17 : (items.length > 4 ? 19 : 21);
      list.style.fontSize = cqw(aPt);
      items.forEach((it, i) => {
        const li = document.createElement('li');
        const n = document.createElement('b'); n.textContent = String(i + 1).padStart(2, '0');
        const txt = document.createElement('span'); txt.textContent = it;
        li.append(n, txt);
        list.appendChild(li);
      });
      ol.appendChild(list);
      s.appendChild(ol);
    }
    const page = mx('page'); page.textContent = slide.page || '';
    s.appendChild(page);
  } else if (slide.type === 'closing') {
    const inner = document.createElement('div');
    inner.className = 'inner';
    const rule = document.createElement('div'); rule.className = 'rule';
    const h2 = document.createElement('h2'); h2.textContent = slide.title;
    const p = document.createElement('p'); p.textContent = slide.subtitle || '';
    inner.append(rule, h2, p);
    const foot = document.createElement('div'); foot.className = 'foot'; foot.textContent = slide.footer || '';
    s.append(inner, foot);
  }

  card.appendChild(s);
  return card;
}

function renderStageMeta() {
  if (!state.deck) {
    stageTitle.textContent = t('stage.preview');
    stageMeta.textContent = t('stage.none');
    return;
  }
  const deck = state.deck;
  stageTitle.textContent = deck.title;
  stageMeta.textContent = t('stage.meta', {
    n: deck.slides.length,
    lang: deck.lang_name,
    dir: deck.dir === 'rtl' ? t('dir.rtl') : t('dir.ltr'),
  });
}

function renderDeck(deck) {
  stage.innerHTML = '';
  deck.slides.forEach((slide) => stage.appendChild(slideEl(slide, deck)));
  renderStageMeta();
  stage.scrollTop = 0;
}

stage.addEventListener('click', (e) => {
  const card = e.target.closest('.slide-card');
  if (!card) return;
  const already = card.classList.contains('focused');
  stage.querySelectorAll('.slide-card').forEach((c) => c.classList.remove('focused'));
  if (already) {
    stage.classList.remove('focus-mode');
    return;
  }
  card.classList.add('focused');
  stage.classList.add('focus-mode');
  card.scrollIntoView({ block: 'start', behavior: 'smooth' });
});

/* ---------------- download ---------------- */

async function download(fmt, btn, statusEl) {
  if (!state.deck) return;
  const label = btn.textContent;
  btn.disabled = true;
  btn.textContent = t('status.building');
  statusEl.textContent = fmt === 'pdf' ? t('status.renderingPdf') : t('status.writingPptx');
  try {
    const res = await fetch('/api/export', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ deck: state.deck, format: fmt }),
    });
    if (!res.ok) {
      let msg = 'export failed';
      try { msg = (await res.json()).error || msg; } catch (_) {}
      throw new Error(msg);
    }
    const blob = await res.blob();
    let name = 'presentation.' + fmt;
    const cd = res.headers.get('Content-Disposition') || '';
    const m = /filename\*=UTF-8''([^;]+)/i.exec(cd);
    if (m) name = decodeURIComponent(m[1]);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    statusEl.textContent = t('status.saved', { name, kb: Math.round(blob.size / 1024) });
  } catch (err) {
    statusEl.textContent = t('status.failed', { msg: err.message });
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}

/* ---------------- boot ---------------- */

const params = new URLSearchParams(location.search);
applyShell(params.get('shell') || 'en', { rerender: true });

if (params.get('demo')) {
  const demoTopic = params.get('topic') || 'الطاقة المتجددة في المغرب';
  const demoLang = params.get('lang') || 'auto';
  const demoTheme = params.get('theme') || 'midnight';
  state.deckLang = demoLang;
  state.theme = demoTheme;
  document.querySelectorAll('#langs button').forEach((b) =>
    b.classList.toggle('on', b.dataset.lang === demoLang));
  document.querySelectorAll('#themes button').forEach((b) =>
    b.classList.toggle('on', b.dataset.theme === demoTheme));
  topicInput.value = demoTopic;
  generate(demoTopic);
}
