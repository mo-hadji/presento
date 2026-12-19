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
  const W = 13.333, H = 7.5, M = 0.9, CW = W - 2 * M;
  const SPINE = 0.12;
  const KICK_Y = 0.5, HEAD_RULE_Y = 0.92, TITLE_Y = 1.06;
  const ZONE_TOP = 2.24, ZONE_BOT = 6.34;
  const FOOT_RULE_Y = 6.66, FOOT_Y = 6.78;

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
    if (spec.spaceBefore) p.style.marginTop = ft(spec.spaceBefore);
    p.style.textAlign = opts.rtl ? 'right' : 'left';
    if (spec.align === 'right') p.style.textAlign = 'right';
    if (spec.align === 'left') p.style.textAlign = 'left';
    if (spec.align === 'center') p.style.textAlign = 'center';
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
  function spine(slide, c, rtl) {
    rect(slide, 0, 0, SPINE, H, hex(c.accent), { rtl });
  }

  function footer(slide, page, c, rtl, ruleW) {
    rect(slide, M, FOOT_RULE_Y, ruleW || CW, 0.006, hex(c.hairline), { rtl });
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

  function pageCounter(slide, page, c, rtl) {
    if (!page) return;
    textBox(slide, W - M - 1.6, KICK_Y + 0.02, 1.6, 0.24,
      [{ runs: [{ text: page, size: 9, color: c.muted, ltr: true }],
         align: rtl ? 'left' : 'right' }], { rtl });
  }

  // kicker row, hairline, title: the top of every content slide
  function head(slide, kicker, title, c, rtl, o) {
    o = o || {};
    const tw = o.width || CW;
    if (kicker) {
      const parts = String(kicker).split('·');
      const num = (parts[0] || '').trim();
      const label = parts.slice(1).join('·').trim();
      if (num && label) {
        // the numeral gets its own box: inside an RTL paragraph the bidi
        // algorithm would drag it to the other end of the line
        textBox(slide, M, KICK_Y, 0.42, 0.26,
          [{ runs: [{ text: displayNumeral(num), size: 9.5, bold: true, color: c.accent, spacing: 160, ltr: true }],
             align: rtl ? 'right' : 'left' }], { rtl });
        textBox(slide, M + 0.5, KICK_Y, tw - 0.5, 0.26,
          [{ runs: [{ text: label, size: 9.5, color: c.accent, bold: true, caps: true, spacing: 160 }] }], { rtl });
      } else {
        textBox(slide, M, KICK_Y, tw, 0.26,
          [{ runs: [{ text: kicker, size: 9.5, color: c.accent, bold: true, caps: true, spacing: 160 }] }], { rtl });
      }
    }
    pageCounter(slide, o.page, c, rtl);
    if (o.rule !== false) rect(slide, M, HEAD_RULE_Y, CW, 0.007, hex(c.hairline), { rtl });
    textBox(slide, M, TITLE_Y, tw, 1.1,
      [{ runs: [{ text: title || '', size: o.titleSize || 33, serif: true, bold: true, color: c.text }], line: 1.02 }], { rtl });
  }

  function card(slide, x, y, w, h, c, rtl) {
    rect(slide, x, y, w, h, hex(c.surface), { rtl });
    rect(slide, x, y, w, 0.055, hex(c.accent), { rtl });
  }

  // a card with its numeral in a rail and the words set against it
  function cardRow(slide, x, y, w, h, num, text, c, rtl, size) {
    const rail = 0.95;
    card(slide, x, y, w, h, c, rtl);
    textBox(slide, x, y, rail, h,
      [{ runs: [{ text: num, size: 21, serif: true, bold: true, color: c.accent, ltr: true }],
         align: 'center' }], { rtl, middle: true });
    rect(slide, x + rail, y + 0.26, 0.006, h - 0.52, hex(c.hairline), { rtl });
    textBox(slide, x + rail + 0.34, y, w - rail - 0.66, h,
      [{ runs: [{ text: text, size: size || 16, color: c.text }], line: 1.16 }], { rtl, middle: true });
  }

  // ── layouts ─────────────────────────────────────────────────────────────
  const LAYOUTS = {
    title(slide, d, c, rtl) {
      const panel = 3.9;
      // the colour panel sits on the trailing edge, the words on the reading edge
      rect(slide, W - panel, 0, panel, H, hex(c.accent), { rtl });
      textBox(slide, W - panel + 0.75, 0.72, 1.9, 0.5,
        [{ runs: [{ text: state.brand.name, size: 24, serif: true, bold: true, color: c.bg }] }], { rtl });
      textBox(slide, W - panel + 0.75, H - 0.98, 1.9, 0.3,
        [{ runs: [{ text: state.brand.owner, size: 10.5, bold: true, caps: true, spacing: 140, color: c.bg, ltr: true }] }], { rtl });
      textBox(slide, W - panel + 0.75, H - 0.62, 1.9, 0.3,
        [{ runs: [{ text: state.brand.copyright, size: 9, color: c.bg, alpha: 80, ltr: true }] }], { rtl });

      const tw = CW - panel - 0.7;
      rect(slide, M, 0.78, 0.09, 0.09, hex(c.accent), { rtl });
      textBox(slide, M + 0.22, 0.7, tw, 0.3,
        [{ runs: [{ text: d.kicker || state.brand.name, size: 10, color: c.accent, bold: true, caps: true, spacing: 200 }] }], { rtl });
      const n = (d.title || '').length;
      const size = n <= 30 ? 50 : (n <= 48 ? 42 : 36);
      textBox(slide, M, 1.28, tw, 4.1, [
        { runs: [{ text: d.title, size: size, serif: true, bold: true, color: c.text }], line: 1.0 },
        { runs: [{ text: d.subtitle, size: 17, color: c.muted }], spaceBefore: 22 },
      ], { rtl });
      const dl = (state.deck && state.deck.lang) || 'en';
      const tagline = (state.brand.tagline && state.brand.tagline[dl]) || '';
      textBox(slide, M, 5.98, tw, 0.3,
        [{ runs: [{ text: tagline, size: 11, color: c.muted }] }], { rtl });
      textBox(slide, M, 5.98, tw, 0.3,
        [{ runs: [{ text: (state.deck && state.deck.lang_name) || '', size: 9, color: c.muted, caps: true, spacing: 140 }],
           align: rtl ? 'left' : 'right' }], { rtl });
      footer(slide, null, c, rtl, CW - panel - 0.7);
    },

    section(slide, d, c, rtl) {
      spine(slide, c, rtl);
      textBox(slide, M - 0.06, 0.72, 6.0, 2.9,
        [{ runs: [{ text: displayNumeral(d.number || '01'), size: 170, serif: true, bold: true, color: c.accent, alpha: 16 }], line: 0.9 }], { rtl });
      pageCounter(slide, d.page, c, rtl);
      rect(slide, M, HEAD_RULE_Y, CW, 0.007, hex(c.hairline), { rtl });
      rect(slide, M, 3.62, 1.3, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 3.88, CW, 1.2,
        [{ runs: [{ text: d.title, size: 40, serif: true, bold: true, color: c.text }], line: 1.02 }], { rtl });
      if (d.subtitle) {
        textBox(slide, M, 5.18, CW, 0.6,
          [{ runs: [{ text: d.subtitle, size: 17, color: c.muted }] }], { rtl });
      }
      // where this part sits in the deck
      rect(slide, M, 6.06, CW, 0.006, hex(c.hairline), { rtl });
      const frac = progress(d.page);
      if (frac) rect(slide, M, 6.04, Math.max(0.4, CW * frac), 0.05, hex(c.accent), { rtl });
      footer(slide, d.page, c, rtl);
    },

    bullets(slide, d, c, rtl) {
      spine(slide, c, rtl);
      head(slide, d.kicker, d.title, c, rtl, { page: d.page });
      const bullets = d.bullets || [];
      const n = bullets.length;
      const cols = n <= 3 ? 1 : 2;
      const rows = Math.ceil(n / Math.max(cols, 1));
      const gap = 0.18;
      const zone = ZONE_BOT - ZONE_TOP;
      const rh = Math.min(1.7, (zone - gap * (rows - 1)) / Math.max(rows, 1));
      const total = rh * rows + gap * (rows - 1);
      const top = ZONE_TOP + Math.max(0, (zone - total) / 2);
      const cw = (CW - gap * (cols - 1)) / cols;
      const size = rows <= 2 ? 16 : 14.5;
      bullets.forEach((b, i) => {
        const col = i % cols, row = Math.floor(i / cols);
        const wide = cols === 2 && i === n - 1 && n % 2 === 1;
        const w = wide ? cw * 2 + gap : cw;
        const x = wide ? M : M + col * (cw + gap);
        const y = top + row * (rh + gap);
        cardRow(slide, x, y, w, rh, String(i + 1).padStart(2, '0'), b, c, rtl, size);
      });
      footer(slide, d.page, c, rtl);
    },

    'two-column'(slide, d, c, rtl) {
      spine(slide, c, rtl);
      head(slide, d.kicker, d.title, c, rtl, { page: d.page });
      const gap = 0.5, cw = (CW - gap) / 2;
      const top = ZONE_TOP, height = ZONE_BOT - ZONE_TOP, headH = 0.94;
      const cols = d.columns || [];
      // a hairline down the gutter: the grid stays visible between the panels
      rect(slide, M + cw + gap / 2, top, 0.006, height, hex(c.hairline), { rtl });
      cols.forEach((column, i) => {
        const x = M + i * (cw + gap);
        card(slide, x, top, cw, height, c, rtl);
        textBox(slide, x + 0.42, top + 0.36, cw - 0.84, 0.3,
          [{ runs: [{ text: column.header, size: 10.5, color: c.accent, bold: true, caps: true, spacing: 140 }] }], { rtl });
        rect(slide, x + 0.42, top + 0.74, cw - 0.84, 0.006, hex(c.hairline), { rtl });
        // every point owns a ruled row, so the panel fills instead of
        // holding a short list in its top third
        const rows = column.bullets || [];
        const rh = (height - headH - 0.2) / Math.max(rows.length, 1);
        rows.forEach((b, j) => {
          const y = top + headH + j * rh;
          textBox(slide, x + 0.42, y, cw - 0.84, rh,
            [{ runs: [{ text: b, size: 14.5, color: c.text }], line: 1.18 }], { rtl, middle: true });
          if (j < rows.length - 1) rect(slide, x + 0.42, y + rh - 0.006, cw - 0.84, 0.005, hex(c.hairline), { rtl });
        });
      });
      footer(slide, d.page, c, rtl);
    },

    quote(slide, d, c, rtl) {
      spine(slide, c, rtl);
      head(slide, null, '', c, rtl, { page: d.page, rule: false });
      // an oversized quotation mark, then the words
      textBox(slide, M, 1.34, 2.2, 1.6,
        [{ runs: [{ text: '\u201d', size: 150, serif: true, bold: true, color: c.accent, alpha: 26 }], line: 0.9 }], { rtl });
      const size = (d.text || '').length < 120 ? 34 : 28;
      textBox(slide, M, 2.35, CW - 0.6, 2.9,
        [{ runs: [{ text: d.text, size: size, serif: true, color: c.text }], line: 1.14 }], { rtl, middle: true });
      rect(slide, M, 5.42, 0.5, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 5.62, CW - 0.6, 0.3,
        [{ runs: [{ text: d.label, size: 10.5, color: c.accent, bold: true, caps: true, spacing: 180 }] }], { rtl });
      footer(slide, d.page, c, rtl);
    },

    stat(slide, d, c, rtl) {
      spine(slide, c, rtl);
      head(slide, d.kicker, d.title || '', c, rtl, { page: d.page });
      textBox(slide, M, 1.42, 8.4, 3.0,
        [{ runs: [{ text: d.value, size: 140, serif: true, bold: true, color: c.accent }], line: 0.95 }], { rtl });
      rect(slide, M, 4.62, CW, 0.008, hex(c.hairline), { rtl });
      rect(slide, M, 4.9, 0.06, 1.2, hex(c.accent), { rtl });
      textBox(slide, M + 0.28, 4.86, CW - 0.28, 0.6,
        [{ runs: [{ text: d.label, size: 22, color: c.text }] }], { rtl });
      if (d.note) {
        textBox(slide, M + 0.28, 5.5, CW * 0.8, 0.8,
          [{ runs: [{ text: d.note, size: 14.5, color: c.muted }], line: 1.2 }], { rtl });
      }
      footer(slide, d.page, c, rtl);
    },

    agenda(slide, d, c, rtl) {
      spine(slide, c, rtl);
      head(slide, null, d.title, c, rtl, { page: d.page });
      const items = d.items || [];
      const cols = items.length > 5 ? 2 : 1;
      const per = Math.ceil(items.length / Math.max(cols, 1));
      const gap = 0.6, colw = cols === 2 ? (CW - gap) / 2 : CW;
      if (cols === 2) rect(slide, M + colw + gap / 2, ZONE_TOP, 0.006, ZONE_BOT - ZONE_TOP, hex(c.hairline), { rtl });
      const rowh = (ZONE_BOT - ZONE_TOP) / Math.max(per, 1);
      items.forEach((item, i) => {
        const col = Math.floor(i / per), row = i % per;
        const x = M + col * (colw + gap);
        const y = ZONE_TOP + row * rowh;
        textBox(slide, x, y, 0.5, rowh,
          [{ runs: [{ text: String(i + 1).padStart(2, '0'), size: 12, serif: true, bold: true, color: c.accent, ltr: true }],
             align: rtl ? 'right' : 'left' }], { rtl, middle: true });
        textBox(slide, x + 0.52, y, colw - 0.52, rowh,
          [{ runs: [{ text: item, size: 16.5, color: c.text }], line: 1.16 }], { rtl, middle: true });
        if (row < per - 1) rect(slide, x, y + rowh - 0.006, colw, 0.005, hex(c.hairline), { rtl });
      });
      footer(slide, d.page, c, rtl);
    },

    closing(slide, d, c, rtl) {
      spine(slide, c, rtl);
      rect(slide, M, 1.78, 1.4, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 2.02, CW, 1.7,
        [{ runs: [{ text: d.title, size: 56, serif: true, bold: true, color: c.text }], line: 1.0 }], { rtl });
      textBox(slide, M, 3.72, CW, 0.7,
        [{ runs: [{ text: d.subtitle, size: 18, color: c.muted }], line: 1.2 }], { rtl });

      const bandY = H - 1.2;
      rect(slide, 0, bandY, W, 1.2, hex(c.accent), { rtl });
      const bandText = hex(pal(state.deck && state.deck.theme, false).bg);
      const bandAlign = rtl ? 'right' : 'left';
      textBox(slide, M, bandY + 0.26, CW * 0.6, 0.35,
        [{ runs: [{ text: state.brand.owner, size: 18, serif: true, bold: true, color: bandText, ltr: true }],
           align: bandAlign }], { rtl });
      textBox(slide, M, bandY + 0.66, CW * 0.6, 0.3,
        [{ runs: [{ text: state.brand.copyright, size: 9.5, color: bandText, alpha: 82, ltr: true }],
           align: bandAlign }], { rtl });
      const dl = (state.deck && state.deck.lang) || 'en';
      const tagline = (state.brand.tagline && state.brand.tagline[dl]) || '';
      textBox(slide, W - M - 4.2, bandY + 0.46, 4.2, 0.3,
        [{ runs: [{ text: tagline, size: 11, color: bandText, alpha: 82 }], align: rtl ? 'left' : 'right' }], { rtl });
    },
  };

  function progress(page) {
    const m = String(page || '').match(/^\s*(\d+)\s*\/\s*(\d+)\s*$/);
    if (!m) return null;
    const total = parseInt(m[2], 10);
    return total ? parseInt(m[1], 10) / total : null;
  }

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

  async function generate(topic, brief) {
    if (state.busy) return;
    state.busy = true;
    $('#send').disabled = true;

    const lang = state.deckLang === 'auto' ? state.shell : state.deckLang;
    const details = (brief || '').trim();
    const bubble = botText(escapeHtml(topic) + (details
      ? '<div class="meta">' + t('brief.withDetails') + '</div>' : ''));
    if (details) bubble.title = details;
    addMessage('user', bubble);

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
          brief: details,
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
    const brief = $('#brief');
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
      const details = brief.value.trim();
      topic.value = '';
      brief.value = '';
      autoGrow();
      generate(value, details);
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
