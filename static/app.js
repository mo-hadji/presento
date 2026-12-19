/* Waraq — the interface.
 *
 * The preview is not a rough approximation: every slide is laid out with the
 * same numbers the PPTX exporter uses (13.333 x 7.5 in, 1 in margins), so what
 * you see in the browser is what lands in the file. 1 inch = 7.5% of the
 * slide's width, which is what cqw gives us.
 */

(function () {
  'use strict';

  // ── geometry, straight from export_pptx.py ──────────────────────────────
  const W = 13.333, H = 7.5, M = 1.0, CW = W - 2 * M;
  const FOOT_RULE_Y = 6.78, FOOT_Y = 6.86;

  const cq = (v) => +(v * 7.5).toFixed(3) + 'cqw';      // inches -> width %
  const pc = (v) => +((v / H) * 100).toFixed(3) + '%';  // inches -> height %
  const ft = (pt) => +((pt / 72) * 7.5).toFixed(3) + 'cqw'; // points -> width %

  // ── state ───────────────────────────────────────────────────────────────
  const state = {
    shell: 'en',
    deckLang: 'auto',
    theme: 'paper',
    length: 'standard',
    deck: null,
    themes: {},
    brand: { owner: 'Mohamed Hadji', copyright: '© 2026 Waraq', name: 'Waraq', tagline: {} },
    ai: false,
    busy: false,
  };

  const $ = (sel) => document.querySelector(sel);
  const el = (tag, cls) => { const n = document.createElement(tag); if (cls) n.className = cls; return n; };
  const hex = (h) => (h && h[0] !== '#' ? '#' + h : h);
  // big numerals are graphic elements: ASCII digits in every language, so the
  // shape reads at 96-170 pt (see export_pptx.display_numeral)
  const displayNumeral = (v) => {
    const s = String(v == null ? '' : v).trim()
      .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660));
    return /^\d+$/.test(s) ? s.padStart(2, '0') : s;
  };
  const rgba = (h, a) => {
    const c = hex(h).replace('#', '');
    const n = parseInt(c.length === 3 ? c.split('').map((x) => x + x).join('') : c, 16);
    return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
  };
  const t = (key, vars) => translate(state.shell, key, vars);

  // ── palette ─────────────────────────────────────────────────────────────
  function pal(theme, inverted) {
    const th = state.themes[theme] || state.themes.paper || {};
    const get = (k) => (inverted && th['invert_' + k]) ? th['invert_' + k] : th[k];
    return {
      bg: get('bg'), surface: get('surface'), text: get('text'), muted: get('muted'),
      accent: get('accent'), hairline: get('hairline'), ghost: get('ghost'),
    };
  }

  // ── drawing primitives (mirror DeckRenderer) ────────────────────────────
  function place(node, x, y, w, h, rtl) {
    node.style.left = cq(rtl ? W - x - w : x);
    node.style.top = pc(y);
    node.style.width = cq(w);
    if (h != null) node.style.height = pc(h);
  }

  function rect(slide, x, y, w, h, color, o) {
    o = o || {};
    const n = el('div', 'rule');
    place(n, x, y, w, h, o.rtl);
    n.style.background = color;
    if (o.alpha != null) n.style.opacity = String(o.alpha / 100);
    if (o.rounded) {
      const r = 0.045 * Math.min(w, h);
      n.style.borderRadius = cq(r);
      n.style.position = 'absolute';
    }
    slide.appendChild(n);
    return n;
  }

  function runEl(run, opts) {
    const span = el('span');
    span.textContent = run.text;
    span.style.fontSize = ft(run.size || 18);
    if (run.serif) span.classList.add('serif');
    if (run.bold) span.style.fontWeight = '700';
    span.style.color = run.color ? hex(run.color) : '';
    if (run.alpha != null) span.style.opacity = String(run.alpha / 100);
    if (run.ltr) { span.dir = 'ltr'; span.style.unicodeBidi = 'isolate'; }
    if (run.caps && !opts.rtl) { span.style.textTransform = 'uppercase'; }
    if (run.spacing && !opts.rtl) span.style.letterSpacing = ft(run.spacing / 100);
    return span;
  }

  function paraEl(spec, opts) {
    const p = el('div');
    p.style.lineHeight = String(spec.line || 1.16);
    if (spec.spaceAfter) p.style.marginBottom = ft(spec.spaceAfter);
    p.style.textAlign = opts.rtl ? 'right' : 'left';
    if (spec.align === 'right') p.style.textAlign = 'right';
    if (spec.align === 'left') p.style.textAlign = 'left';
    p.style.display = 'flex';
    if (spec.marker) {
      const mk = el('span');
      mk.style.flex = '0 0 ' + cq(spec.marl || 0.4);
      mk.style.fontSize = ft(spec.marker.size);
      if (spec.marker.serif) mk.classList.add('serif');
      mk.style.fontWeight = '700';
      mk.style.color = hex(spec.marker.color);
      mk.textContent = spec.marker.text;
      p.appendChild(mk);
    }
    const tx = el('span');
    tx.style.flex = '1 1 auto';
    tx.style.minWidth = '0';
    spec.runs.forEach((r) => tx.appendChild(runEl(r, opts)));
    p.appendChild(tx);
    return p;
  }

  function textBox(slide, x, y, w, h, paras, o) {
    o = o || {};
    const n = el('div', 's');
    place(n, x, y, w, h, o.rtl);
    n.style.display = 'flex';
    n.style.flexDirection = 'column';
    n.style.justifyContent = o.middle ? 'center' : 'flex-start';
    paras.forEach((p) => n.appendChild(paraEl(p, o)));
    slide.appendChild(n);
    return n;
  }

  // ── furniture ───────────────────────────────────────────────────────────
  // Every coordinate below is a left-to-right coordinate. place() mirrors it
  // for RTL, so a caller must never mirror by hand.
  function footer(slide, page, c, rtl) {
    rect(slide, M, FOOT_RULE_Y, CW, 0.006, hex(c.hairline), { rtl });
    textBox(slide, M, FOOT_Y, CW * 0.62, 0.24,
      [{ runs: [{ text: state.brand.owner + ' · ' + state.brand.copyright, size: 8.5, color: c.muted, ltr: true }],
         align: rtl ? 'right' : 'left' }],
      { rtl });
    if (page) {
      textBox(slide, W - M - 1.6, FOOT_Y, 1.6, 0.24,
        [{ runs: [{ text: page, size: 8.5, color: c.muted, ltr: true }],
           align: rtl ? 'left' : 'right' }],
        { rtl });
    }
  }

  function header(slide, kicker, title, c, rtl, titleSize, width) {
    const tw = width || CW;
    if (kicker) {
      textBox(slide, M, 0.85, tw, 0.28,
        [{ runs: [{ text: kicker, size: 10.5, color: c.accent, bold: true, caps: true, spacing: 160 }] }],
        { rtl });
    }
    textBox(slide, M, 1.16, tw, 1.35,
      [{ runs: [{ text: title, size: titleSize || 32, serif: true, bold: true, color: c.text }], line: 1.04 }],
      { rtl });
    rect(slide, M, 2.62, CW, 0.008, hex(c.hairline), { rtl });
  }

  // ── layouts ─────────────────────────────────────────────────────────────
  const LAYOUTS = {
    title(slide, d, c, rtl) {
      rect(slide, 0, 0, 0.24, H, hex(c.accent), { rtl });
      rect(slide, M, 0.88, 0.09, 0.09, hex(c.accent), { rtl });
      textBox(slide, M + 0.22, 0.8, 4.0, 0.3,
        [{ runs: [{ text: state.brand.name, size: 12.5, serif: true, bold: true, color: c.text, spacing: 60 }] }], { rtl });
      textBox(slide, M, 2.0, CW, 0.3,
        [{ runs: [{ text: d.kicker, size: 11, color: c.accent, bold: true, caps: true, spacing: 200 }] }], { rtl });
      const n = (d.title || '').length;
      const size = n <= 40 ? 50 : (n <= 62 ? 42 : 34);
      textBox(slide, M, 2.35, CW, 2.3,
        [{ runs: [{ text: d.title, size: size, serif: true, bold: true, color: c.text }], line: 1.03 }], { rtl });
      rect(slide, M, 4.95, 1.5, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 5.2, CW, 0.7,
        [{ runs: [{ text: d.subtitle, size: 18, color: c.muted }], line: 1.2 }], { rtl });
      footer(slide, null, c, rtl);
    },

    section(slide, d, c, rtl) {
      textBox(slide, M - 0.06, 0.35, 6.0, 2.9,
        [{ runs: [{ text: displayNumeral(d.number || '01'), size: 170, serif: true, bold: true, color: c.accent, alpha: 18 }], line: 0.9 }], { rtl });
      rect(slide, M, 3.55, 1.3, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 3.8, CW, 1.2,
        [{ runs: [{ text: d.title, size: 40, serif: true, bold: true, color: c.text }], line: 1.02 }], { rtl });
      if (d.subtitle) {
        textBox(slide, M, 5.15, CW, 0.6,
          [{ runs: [{ text: d.subtitle, size: 17, color: c.muted }], line: 1.2 }], { rtl });
      }
      footer(slide, d.page, c, rtl);
    },

    bullets(slide, d, c, rtl) {
      const num = ((d.kicker || '').split('·')[0] || '').trim();
      const isNum = /^\d+$/.test(num);
      header(slide, d.kicker, d.title, c, rtl, 32, isNum ? CW - 3.1 : null);
      if (isNum) {
        textBox(slide, W - M - 3.2, 0.35, 3.2, 1.7,
          [{ runs: [{ text: displayNumeral(num), size: 96, serif: true, bold: true, color: c.ghost }],
             line: 0.9, align: rtl ? 'left' : 'right' }], { rtl });
      }
      const bullets = d.bullets || [];
      const panelH = Math.min(4.0, Math.max(2.6, 0.95 + bullets.length * 0.85));
      rect(slide, M, 2.88, CW, panelH, hex(c.surface), { rtl, rounded: true });

      const size = bullets.length <= 3 ? 24 : 20;
      const paras = bullets.map((b, i) => {
        if (d.numbered) {
          return {
            marker: { text: String(i + 1).padStart(2, '0'), size: size - 3, serif: true, color: c.accent },
            marl: 0.55,
            runs: [{ text: b, size: size, color: c.text }],
            spaceAfter: 20, line: 1.12,
          };
        }
        return {
          marker: { text: '•', size: size, color: c.accent },
          marl: 0.4,
          runs: [{ text: b, size: size, color: c.text }],
          spaceAfter: 20, line: 1.12,
        };
      });
      textBox(slide, M + 0.55, 2.88, CW - 1.1, panelH, paras, { rtl, middle: true });
      footer(slide, d.page, c, rtl);
    },

    'two-column'(slide, d, c, rtl) {
      header(slide, d.kicker, d.title, c, rtl);
      const gap = 0.4, cw = (CW - gap) / 2, top = 2.95;
      const cols = d.columns || [];
      const cpl = 28;   // characters per line; the exporter uses the same numbers
      const lines = Math.max.apply(null, cols.map((col) => col.bullets
        .reduce((n, b) => n + Math.max(1, Math.ceil(b.length / (rtl ? cpl : 36))), 0)).concat([1]));
      const height = Math.min(3.9, Math.max(2.3, 1.3 + lines * 0.32));
      cols.forEach((column, i) => {
        const x = M + i * (cw + gap);
        rect(slide, x, top, cw, height, hex(c.surface), { rtl, rounded: true });
        textBox(slide, x + 0.45, top + 0.36, cw - 0.9, 0.3,
          [{ runs: [{ text: column.header, size: 11, color: c.accent, bold: true, caps: true, spacing: 140 }] }], { rtl });
        const paras = column.bullets.map((b) => ({
          marker: { text: '•', size: 15.5, color: c.accent },
          marl: 0.28,
          runs: [{ text: b, size: 15.5, color: c.text }],
          spaceAfter: 11, line: 1.1,
        }));
        textBox(slide, x + 0.45, top + 0.95, cw - 0.9, height - 1.2, paras, { rtl });
      });
      footer(slide, d.page, c, rtl);
    },

    quote(slide, d, c, rtl) {
      rect(slide, M, 1.95, 0.07, 2.7, hex(c.accent), { rtl });
      const size = (d.text || '').length < 120 ? 34 : 28;
      textBox(slide, M + 0.6, 1.55, CW - 0.6, 3.6,
        [{ runs: [{ text: d.text, size: size, serif: true, color: c.text }], line: 1.12 }], { rtl, middle: true });
      textBox(slide, M + 0.6, 5.35, CW - 0.6, 0.3,
        [{ runs: [{ text: d.label, size: 10.5, color: c.accent, bold: true, caps: true, spacing: 180 }] }], { rtl });
      footer(slide, d.page, c, rtl);
    },

    stat(slide, d, c, rtl) {
      textBox(slide, M, 1.3, CW, 3.1,
        [{ runs: [{ text: d.value, size: 150, serif: true, bold: true, color: c.accent }], line: 0.95 }], { rtl });
      rect(slide, M, 4.55, CW, 0.008, hex(c.hairline), { rtl });
      textBox(slide, M, 4.85, CW * 0.85, 0.7,
        [{ runs: [{ text: d.label, size: 24, color: c.text }], line: 1.2 }], { rtl });
      if (d.note) {
        textBox(slide, M, 5.6, CW * 0.85, 0.8,
          [{ runs: [{ text: d.note, size: 16, color: c.muted }], line: 1.25 }], { rtl });
      }
      footer(slide, d.page, c, rtl);
    },

    agenda(slide, d, c, rtl) {
      header(slide, '', d.title, c, rtl);
      const items = d.items || [];
      const cols = items.length > 5 ? 2 : 1;
      const per = Math.ceil(items.length / cols);
      const gap = 0.6, colw = cols === 2 ? (CW - gap) / 2 : CW, top = 2.98;
      const rowh = Math.min(0.8, (6.45 - top) / Math.max(per, 1));
      items.forEach((item, i) => {
        const col = Math.floor(i / per), row = i % per;
        const x = M + col * (colw + gap);
        const y = top + row * rowh;
        textBox(slide, x, y, colw, rowh,
          [{ marker: { text: String(i + 1).padStart(2, '0'), size: 12, serif: true, color: c.accent },
             marl: 0.42,
             runs: [{ text: item, size: 17, color: c.text }], line: 1.15 }], { rtl, middle: true });
        if (row < per - 1) rect(slide, x, y + rowh - 0.07, colw, 0.005, hex(c.hairline), { rtl });
      });
      footer(slide, d.page, c, rtl);
    },

    closing(slide, d, c, rtl) {
      rect(slide, M, 1.85, 1.4, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 2.1, CW, 1.7,
        [{ runs: [{ text: d.title, size: 58, serif: true, bold: true, color: c.text }], line: 1.0 }], { rtl });
      textBox(slide, M, 3.85, CW, 0.7,
        [{ runs: [{ text: d.subtitle, size: 18, color: c.muted }], line: 1.2 }], { rtl });

      const bandY = H - 1.35;
      rect(slide, 0, bandY, W, 1.35, hex(c.accent), { rtl });
      const bandText = hex(pal(state.deck && state.deck.theme, false).bg);
      const bandAlign = rtl ? 'right' : 'left';
      textBox(slide, M, bandY + 0.3, CW * 0.6, 0.35,
        [{ runs: [{ text: state.brand.owner, size: 19, serif: true, bold: true, color: bandText, ltr: true }],
           align: bandAlign }], { rtl });
      textBox(slide, M, bandY + 0.74, CW * 0.6, 0.3,
        [{ runs: [{ text: state.brand.copyright, size: 10, color: bandText, alpha: 82, ltr: true }],
           align: bandAlign }], { rtl });
      const tagline = (state.brand.tagline && state.brand.tagline[d.lang || 'en']) || state.brand.tagline.en || '';
      textBox(slide, W - M - 4.2, bandY + 0.55, 4.2, 0.3,
        [{ runs: [{ text: tagline, size: 11, color: bandText, alpha: 82 }], align: rtl ? 'left' : 'right' }], { rtl });
    },
  };

  // ── slide + card ────────────────────────────────────────────────────────
  const TYPE_NAMES = {
    title: 'title', agenda: 'agenda', section: 'section', bullets: 'bullets',
    'two-column': 'two-column', quote: 'quote', stat: 'stat', closing: 'closing',
  };

  function renderSlide(deck, data) {
    const rtl = deck.dir === 'rtl';
    const inverted = data.type === 'section' || data.type === 'closing';
    const c = pal(deck.theme, inverted);
    const slide = el('div', 'slide');
    slide.dir = rtl ? 'rtl' : 'ltr';
    slide.lang = deck.lang || 'en';
    slide.style.background = hex(data.type === 'quote' ? c.surface : c.bg);
    const fn = LAYOUTS[data.type] || LAYOUTS.bullets;
    fn(slide, data, c, rtl);
    return slide;
  }

  function renderDeck(deck) {
    state.deck = deck;
    const stage = $('#stage');
    stage.innerHTML = '';
    deck.slides.forEach((data, i) => {
      const card = el('div', 'card');
      const bar = el('div', 'card-bar');
      const num = el('span', 'num');
      num.textContent = String(i + 1).padStart(2, '0');
      const type = el('span', 'type');
      type.textContent = TYPE_NAMES[data.type] || data.type;
      bar.appendChild(num);
      bar.appendChild(type);
      card.appendChild(bar);
      card.appendChild(renderSlide(deck, data));
      card.addEventListener('click', () => openLightbox(deck, data, i));
      stage.appendChild(card);
    });

    $('#stageTitle').textContent = deck.title || '';
    $('#stageMeta').textContent = t('stage.meta', {
      n: deck.slides.length,
      lang: (deck.lang || 'en').toUpperCase(),
      dir: deck.dir === 'rtl' ? t('dir.rtl') : t('dir.ltr'),
    });
  }

  function openLightbox(deck, data, i) {
    const box = el('div', 'lightbox');
    const card = el('div', 'card');
    const bar = el('div', 'card-bar');
    const num = el('span', 'num');
    num.textContent = String(i + 1).padStart(2, '0');
    const type = el('span', 'type');
    type.textContent = TYPE_NAMES[data.type] || data.type;
    bar.appendChild(num); bar.appendChild(type);
    card.appendChild(bar);
    card.appendChild(renderSlide(deck, data));
    box.appendChild(card);
    box.addEventListener('click', (e) => { if (e.target === box) box.remove(); });
    document.body.appendChild(box);
  }

  // ── chat ────────────────────────────────────────────────────────────────
  function addMessage(kind, node) {
    const msg = el('div', 'msg ' + kind);
    msg.appendChild(node);
    const box = $('#messages');
    box.appendChild(msg);
    box.scrollTop = box.scrollHeight;
    return msg;
  }

  function botText(html) {
    const p = el('div');
    p.innerHTML = html;
    return p;
  }

  function emptyState() {
    const box = $('#messages');
    box.innerHTML = '';
    const head = el('div', 'msg bot');
    head.innerHTML = '<span class="msg-strong">' + t('empty.heading') + '</span>' + t('empty.body');
    box.appendChild(head);
  }

  async function generate(topic) {
    if (state.busy) return;
    state.busy = true;
    $('#send').disabled = true;

    const lang = state.deckLang === 'auto' ? state.shell : state.deckLang;
    addMessage('user', botText(escapeHtml(topic)));

    const status = addMessage('bot', botText('<span class="spinner"></span>' + t('status.building')));

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic: topic,
          lang: lang,
          theme: state.theme,
          length: state.length,
          ai: state.ai,
        }),
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'unknown error');

      const deck = data.deck;
      renderDeck(deck);

      status.remove();
      const card = el('div');
      card.innerHTML =
        '<span class="msg-strong">' + escapeHtml(deck.title) + '</span>' +
        '<span class="meta">' + t('card.slides', { n: deck.slides.length }) + ' · ' +
        t(deck.engine === 'ai' ? 'card.engine.ai' : 'card.engine.template') + '</span>';
      const actions = el('div', 'actions');
      card.appendChild(actions);
      const msg = addMessage('bot', card);

      await attachDownloads(deck, actions);
    } catch (err) {
      status.remove();
      addMessage('bot', botText(escapeHtml(t('error.generate', { msg: err.message }))));
    } finally {
      state.busy = false;
      $('#send').disabled = false;
    }
  }

  async function attachDownloads(deck, actions) {
    const note = el('div', 'meta');
    note.innerHTML = '<span class="spinner"></span>' + t('status.writingPptx');
    actions.parentNode.insertBefore(note, actions.nextSibling);

    for (const fmt of ['pptx', 'pdf']) {
      note.innerHTML = '<span class="spinner"></span>' +
        t(fmt === 'pptx' ? 'status.writingPptx' : 'status.renderingPdf');
      try {
        const res = await fetch('/api/export', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ deck: deck, format: fmt }),
        });
        if (!res.ok) throw new Error('export ' + res.status);
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const name = (deck.title || 'waraq').replace(/[^\w\u0600-\u06FF\- ]+/g, '').trim().replace(/\s+/g, '-').toLowerCase() || 'waraq-deck';
        const a = el('a', 'dl' + (fmt === 'pptx' ? ' primary' : ''));
        a.href = url;
        a.download = name + '.' + fmt;
        a.textContent = t(fmt === 'pptx' ? 'btn.pptx' : 'btn.pdf');
        actions.appendChild(a);
      } catch (err) {
        note.innerHTML = escapeHtml(t('status.failed', { msg: err.message }));
      }
    }
    note.innerHTML = '';
    note.remove();
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => (
      { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
    ));
  }

  // ── shell language ──────────────────────────────────────────────────────
  function applyShell(lang) {
    state.shell = lang;
    const meta = I18N[lang] || I18N.en;
    document.documentElement.lang = lang;
    document.documentElement.dir = meta.dir;

    document.querySelectorAll('[data-i18n]').forEach((n) => {
      const key = n.getAttribute('data-i18n');
      n.textContent = translate(lang, key);
    });
    document.querySelectorAll('[data-i18n-ph]').forEach((n) => {
      n.setAttribute('placeholder', translate(lang, n.getAttribute('data-i18n-ph')));
    });
    document.querySelectorAll('[data-i18n-label]').forEach((n) => {
      n.setAttribute('aria-label', translate(lang, n.getAttribute('data-i18n-label')));
    });
    document.querySelectorAll('#shellLangs button').forEach((b) => {
      b.classList.toggle('on', b.getAttribute('data-shell') === lang);
    });
    const pill = $('#aiPill');
    if (!pill.hidden) pill.textContent = t(state.ai ? 'ai.on' : 'ai.off');

    if (state.deck) {
      $('#stageMeta').textContent = t('stage.meta', {
        n: state.deck.slides.length,
        lang: (state.deck.lang || 'en').toUpperCase(),
        dir: state.deck.dir === 'rtl' ? t('dir.rtl') : t('dir.ltr'),
      });
    } else {
      emptyState();
    }
    try { localStorage.setItem('waraq.shell', lang); } catch (e) {}
  }

  // ── wiring ──────────────────────────────────────────────────────────────
  function setSeg(container, attr, value) {
    container.querySelectorAll('button').forEach((b) => {
      b.classList.toggle('on', b.getAttribute(attr) === value);
    });
  }

  function wire() {
    document.querySelectorAll('#shellLangs button').forEach((b) => {
      b.addEventListener('click', () => applyShell(b.getAttribute('data-shell')));
    });
    document.querySelectorAll('#langs button').forEach((b) => {
      b.addEventListener('click', () => {
        state.deckLang = b.getAttribute('data-lang');
        setSeg($('#langs'), 'data-lang', state.deckLang);
      });
    });
    document.querySelectorAll('#themes button').forEach((b) => {
      b.addEventListener('click', () => {
        state.theme = b.getAttribute('data-theme');
        setSeg($('#themes'), 'data-theme', state.theme);
      });
    });
    $('#length').addEventListener('change', (e) => { state.length = e.target.value; });

    const topic = $('#topic');
    const autoGrow = () => {
      topic.style.height = 'auto';
      topic.style.height = Math.min(topic.scrollHeight, 120) + 'px';
    };
    topic.addEventListener('input', autoGrow);
    topic.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        $('#composer').requestSubmit();
      }
    });

    $('#composer').addEventListener('submit', (e) => {
      e.preventDefault();
      const value = topic.value.trim();
      if (!value || state.busy) return;
      topic.value = '';
      autoGrow();
      generate(value);
    });
  }

  // ── boot ────────────────────────────────────────────────────────────────
  async function boot() {
    const params = new URLSearchParams(location.search);

    try {
      const r = await fetch('/api/themes');
      const j = await r.json();
      if (j.ok) {
        state.themes = j.themes;
        state.brand = j.brand;
      }
    } catch (e) { /* the preview still works with defaults */ }

    try {
      const r = await fetch('/api/health');
      const j = await r.json();
      state.ai = !!j.ai;
      const pill = $('#aiPill');
      pill.hidden = false;
      pill.textContent = t(state.ai ? 'ai.on' : 'ai.off');
      pill.title = j.ai_error || '';
    } catch (e) {}

    let saved = null;
    try { saved = localStorage.getItem('waraq.shell'); } catch (e) {}
    const shell = params.get('shell') || saved || (navigator.language || 'en').slice(0, 2);
    applyShell(I18N[shell] ? shell : 'en');

    if (params.get('theme')) {
      state.theme = params.get('theme');
      setSeg($('#themes'), 'data-theme', state.theme);
    }
    if (params.get('lang')) {
      state.deckLang = params.get('lang');
      setSeg($('#langs'), 'data-lang', state.deckLang);
    }
    if (params.get('length')) {
      state.length = params.get('length');
      $('#length').value = state.length;
    }

    wire();

    if (params.get('demo')) {
      const topic = params.get('topic') ||
        (state.shell === 'ar' ? 'الطاقة المتجددة في المغرب'
          : state.shell === 'fr' ? 'La transformation numérique des PME'
          : 'How AI is changing education');
      $('#messages').innerHTML = '';
      await generate(topic);
      const idx = parseInt(params.get('scroll') || '0', 10);
      if (idx > 0) {
        const cards = document.querySelectorAll('#stage .card');
        if (cards[idx]) cards[idx].scrollIntoView({ block: 'start' });
      }
    }
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
