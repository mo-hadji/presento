/* Waraq — the interface.
 *
 * The preview is not a rough approximation: every slide is laid out with the
 * same numbers the PPTX exporter uses (13.333 x 7.5 in), so what you see in
 * the browser is what lands in the file. 1 inch = 7.5% of the slide's width,
 * which is what cqw gives us.
 *
 * Direction is handled in one place: place() mirrors a left-based x for RTL
 * decks, so every coordinate below is a left-to-right coordinate.
 */

(function () {
  'use strict';

  // ── geometry, straight from export_pptx.py ──────────────────────────────
  const W = 13.333, H = 7.5, M = 0.72;
  const PANEL = 3.9, GUT = 0.55;
  const CW = W - 2 * M - PANEL - GUT;
  const PILL_H = 0.36, HEAD_Y = 0.54, TITLE_Y = 1.10;
  const ZONE_TOP = 2.34, ZONE_BOT = 6.28;
  const FOOT_RULE_Y = 6.72, FOOT_Y = 6.84;
  const PANEL_TITLE = 5.2;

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
  const t = (key, vars) => translate(state.shell, key, vars);

  // ── palette ─────────────────────────────────────────────────────────────
  function pal(theme, inverted) {
    const th = state.themes[theme] || state.themes.paper || {};
    const get = (k) => (inverted && th['invert_' + k]) ? th['invert_' + k] : th[k];
    return {
      bg: get('bg'), surface: get('surface'), card: get('card'), text: get('text'),
      muted: get('muted'), accent: get('accent'), hairline: get('hairline'),
      ghost: get('ghost'), navy: get('navy'), panel: get('panel'),
      tint: get('tint'), onPanel: get('on_panel'),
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
    if (o.rounded) n.style.borderRadius = cq(o.radius == null ? 0.12 : o.radius);
    if (o.line) { n.style.border = '1px solid ' + o.line; }
    slide.appendChild(n);
    return n;
  }

  function disc(slide, x, y, d, color, o) {
    o = o || {};
    const n = el('div', 'rule');
    place(n, x, y, d, d, o.rtl);
    n.style.background = color;
    n.style.borderRadius = '50%';
    if (o.alpha != null) n.style.opacity = String(o.alpha / 100);
    slide.appendChild(n);
    return n;
  }

  function picture(slide, src, x, y, w, h, o) {
    o = o || {};
    const img = el('img', 'art');
    place(img, x, y, w, h, o.rtl);
    img.src = src;
    img.alt = '';
    img.style.objectFit = 'contain';
    slide.appendChild(img);
    return img;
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
    spec.runs.forEach((r) => p.appendChild(runEl(r, opts)));
    return p;
  }

  function textBox(slide, x, y, w, h, paras, o) {
    o = o || {};
    const n = el('div', 's');
    place(n, x, y, w, h, o.rtl);
    if (o.nowrap) n.style.whiteSpace = 'nowrap';
    n.style.display = 'flex';
    n.style.flexDirection = 'column';
    n.style.justifyContent = o.middle ? 'center' : 'flex-start';
    paras.forEach((p) => n.appendChild(paraEl(p, o)));
    slide.appendChild(n);
    return n;
  }

  // the same rough width estimate the exporter uses for pills
  function textW(text, size, spacing) {
    text = String(text || '');
    const wide = /[\u0600-\u06ff]/.test(text) || /[àâçéèêëîïôûùüÿœæ]/.test(text);
    const per = (wide ? 0.0080 : 0.0072) * size + ((spacing || 0) / 100) * 0.011;
    return Math.max(0.34, text.length * per);
  }

  // ── furniture ───────────────────────────────────────────────────────────
  function pill(slide, x, y, label, c, rtl, o) {
    o = o || {};
    const size = o.size || 9;
    const spacing = o.spacing == null ? 130 : o.spacing;
    const icon = o.icon;
    const tw = textW(label, size, spacing);
    const lead = icon ? 0.5 : 0.26;
    const w = tw + lead + 0.26;
    rect(slide, x, y, w, PILL_H, hex(o.fill || c.navy), { rtl, rounded: true, radius: PILL_H / 2 });
    if (icon) {
      picture(slide, '/art/icon-' + icon + '.png', x + 0.21,
        y + (PILL_H - 0.19) / 2, 0.19, 0.19, { rtl });
    }
    textBox(slide, x + lead, y, w - lead - 0.14, PILL_H,
      [{ runs: [{ text: label, size: size, bold: true, color: o.fg || c.onPanel, caps: true, spacing: spacing }],
         align: rtl ? 'right' : 'left' }], { rtl, middle: true, nowrap: true });
    return w;
  }

  function chip(slide, page, c, rtl) {
    if (!page) return;
    const w = 1.02;
    const x = M + CW - w;
    rect(slide, x, HEAD_Y, w, PILL_H, hex(c.tint), { rtl, rounded: true, radius: PILL_H / 2 });
    textBox(slide, x, HEAD_Y, w, PILL_H,
      [{ runs: [{ text: String(page), size: 8.5, bold: true, color: c.navy, spacing: 60, ltr: true }],
         align: 'center' }], { rtl, middle: true });
  }

  function footer(slide, page, c, rtl, ruleW) {
    rect(slide, M, FOOT_RULE_Y, ruleW || CW, 0.006, hex(c.hairline), { rtl });
    textBox(slide, M, FOOT_Y, CW * 0.72, 0.22,
      [{ runs: [{ text: state.brand.owner + ' · ' + state.brand.copyright, size: 8, color: c.muted, ltr: true }],
         align: rtl ? 'right' : 'left' }], { rtl });
  }

  function head(slide, kicker, title, c, rtl, o) {
    o = o || {};
    const tw = o.width || CW;
    if (kicker) pill(slide, M, HEAD_Y, String(kicker), c, rtl, { icon: o.icon });
    chip(slide, o.page, c, rtl);
    const n = (title || '').length;
    const size = n <= 52 ? (o.titleSize || 30) : Math.max(21, (o.titleSize || 30) - 3);
    textBox(slide, M, TITLE_Y, tw, 1.1,
      [{ runs: [{ text: title || '', size: size, serif: true, bold: true, color: c.text }], line: 1.04 }], { rtl });
  }

  function card(slide, x, y, w, h, c, rtl) {
    rect(slide, x, y, w, h, hex(c.card), { rtl, rounded: true, radius: 0.14, line: hex(c.hairline) });
  }

  function numDisc(slide, x, y, d, text, c, rtl, size) {
    disc(slide, x, y, d, hex(c.accent), { rtl });
    textBox(slide, x, y, d, d,
      [{ runs: [{ text: text, size: size || 12.5, serif: true, bold: true, color: c.onPanel, ltr: true }],
         align: 'center' }], { rtl, middle: true });
  }

  function iconDisc(slide, x, y, d, icon, c, rtl) {
    disc(slide, x, y, d, hex(c.navy), { rtl });
    picture(slide, '/art/icon-' + icon + '.png', x + d * 0.27, y + d * 0.27,
      d * 0.46, d * 0.46, { rtl });
  }

  // the navy panel down the trailing edge, with its illustration
  function panel(slide, d, c, rtl, o) {
    o = o || {};
    const p = o.width || PANEL;
    const px = W - p;
    rect(slide, px, 0, p, H, hex(c.panel), { rtl });
    const dd = 3.6;
    disc(slide, px + p - dd * 0.62, H - dd * 0.55, dd, hex(c.accent), { rtl, alpha: 13 });
    const slug = d.art || 'ideas';
    picture(slide, '/art/' + slug + '.png',
      px + (o.inset || 0.62), o.artTop || 1.62, p - 2 * (o.inset || 0.62), o.artH || 3.55, { rtl });
    if (o.showBrand !== false) {
      textBox(slide, px + (o.inset || 0.62), 0.46, 2.2, 0.3,
        [{ runs: [{ text: state.brand.name, size: 13, serif: true, bold: true, color: c.onPanel, ltr: true }],
           align: rtl ? 'right' : 'left' }], { rtl });
      rect(slide, px + (o.inset || 0.62), 0.84, 0.34, 0.045, hex(c.accent), { rtl });
    }
    return px;
  }

  // ── layouts ─────────────────────────────────────────────────────────────
  const LAYOUTS = {
    title(slide, d, c, rtl) {
      const p = PANEL_TITLE;
      panel(slide, d, c, rtl, { width: p, inset: 0.72, artTop: 1.42, artH: 4.0 });
      textBox(slide, W - p + 0.72, H - 0.92, 2.4, 0.26,
        [{ runs: [{ text: state.brand.owner, size: 9.5, bold: true, caps: true, spacing: 150, color: c.onPanel, ltr: true }],
           align: rtl ? 'right' : 'left' }], { rtl });
      textBox(slide, W - p + 0.72, H - 0.62, 2.4, 0.26,
        [{ runs: [{ text: state.brand.copyright, size: 8.5, color: c.onPanel, alpha: 72, ltr: true }],
           align: rtl ? 'right' : 'left' }], { rtl });

      const tw = W - p - M - 0.62;
      pill(slide, M, 1.16, d.kicker || state.brand.name, c, rtl,
        { icon: d.icon, size: 9.5, spacing: 180 });
      const n = (d.title || '').length;
      const size = n <= 32 ? 46 : (n <= 52 ? 38 : 32);
      textBox(slide, M, 1.86, tw, 2.9, [
        { runs: [{ text: d.title, size: size, serif: true, bold: true, color: c.text }], line: 1.02 },
        { runs: [{ text: d.subtitle, size: 16.5, color: c.muted }], spaceBefore: 18, line: 1.2 },
      ], { rtl });
      const dl = (state.deck && state.deck.lang) || 'en';
      const tagline = (state.brand.tagline && state.brand.tagline[dl]) || '';
      rect(slide, M, 5.72, 0.5, 0.045, hex(c.accent), { rtl });
      textBox(slide, M, 5.92, tw, 0.3,
        [{ runs: [{ text: tagline, size: 11, color: c.muted }] }], { rtl });
      textBox(slide, M, 5.92, tw, 0.3,
        [{ runs: [{ text: (state.deck && state.deck.lang_name) || '', size: 8.5, color: c.muted, caps: true, spacing: 150 }],
           align: rtl ? 'left' : 'right' }], { rtl });
      footer(slide, null, c, rtl, tw);
    },

    section(slide, d, c, rtl) {
      panel(slide, d, c, rtl, { artTop: 1.9, artH: 3.2, inset: 0.55 });
      pill(slide, M, HEAD_Y, (d.kicker || '').trim() || state.brand.name, c, rtl,
        { icon: 'layers', fill: c.accent, fg: c.onPanel });
      chip(slide, d.page, c, rtl);
      // the part number as a pale graphic behind the words
      textBox(slide, M - 0.04, 1.16, 3.4, 2.4,
        [{ runs: [{ text: displayNumeral(d.number || '01'), size: 132, serif: true, bold: true, color: c.accent, alpha: 18 }], line: 0.9 }], { rtl });
      rect(slide, M, 3.62, 0.9, 0.05, hex(c.accent), { rtl });
      textBox(slide, M, 3.86, CW, 1.4,
        [{ runs: [{ text: d.title, size: 36, serif: true, bold: true, color: c.text }], line: 1.04 }], { rtl });
      if (d.subtitle) {
        textBox(slide, M, 5.2, CW * 0.92, 0.7,
          [{ runs: [{ text: d.subtitle, size: 15, color: c.muted }], line: 1.2 }], { rtl });
      }
      rect(slide, M, 6.24, CW, 0.006, hex(c.hairline), { rtl });
      const frac = progress(d.page);
      if (frac) rect(slide, M, 6.22, Math.max(0.4, CW * frac), 0.05, hex(c.accent), { rtl });
      footer(slide, d.page, c, rtl);
    },

    bullets(slide, d, c, rtl) {
      panel(slide, d, c, rtl);
      head(slide, d.kicker, d.title, c, rtl, { page: d.page, icon: d.icon });
      const bullets = d.bullets || [];
      const n = bullets.length;
      const cols = n <= 3 ? 1 : 2;
      const rows = Math.ceil(n / Math.max(cols, 1));
      const gap = 0.2;
      const zone = ZONE_BOT - ZONE_TOP;
      const rh = Math.min(1.18, (zone - gap * (rows - 1)) / Math.max(rows, 1));
      const total = rh * rows + gap * (rows - 1);
      const top = ZONE_TOP + Math.max(0, (zone - total) / 2);
      const cw = (CW - gap * (cols - 1)) / cols;
      let size = cols === 1 ? 15 : 12.5;
      if (rows >= 4) size = 12;
      bullets.forEach((b, i) => {
        const col = i % cols, row = Math.floor(i / cols);
        const wide = cols === 2 && i === n - 1 && n % 2 === 1;
        const w = wide ? cw * 2 + gap : cw;
        const x = wide ? M : M + col * (cw + gap);
        const y = top + row * (rh + gap);
        card(slide, x, y, w, rh, c, rtl);
        const dd = 0.46;
        numDisc(slide, x + 0.26, y + (rh - dd) / 2, dd, String(i + 1).padStart(2, '0'), c, rtl);
        const tx = x + 0.26 + dd + 0.22;
        textBox(slide, tx, y, w - (tx - x) - 0.28, rh,
          [{ runs: [{ text: b, size: size, color: c.text }], line: 1.18 }], { rtl, middle: true });
      });
      footer(slide, d.page, c, rtl);
    },

    'two-column'(slide, d, c, rtl) {
      panel(slide, d, c, rtl);
      head(slide, d.kicker, d.title, c, rtl, { page: d.page, icon: d.icon });
      const gap = 0.24, cw = (CW - gap) / 2;
      const top = ZONE_TOP, height = ZONE_BOT - ZONE_TOP, headH = 0.92;
      (d.columns || []).forEach((column, i) => {
        const x = M + i * (cw + gap);
        card(slide, x, top, cw, height, c, rtl);
        iconDisc(slide, x + 0.3, top + 0.32, 0.42, i === 0 ? (d.icon || 'lightbulb') : 'sparkles', c, rtl);
        textBox(slide, x + 0.86, top + 0.34, cw - 1.1, 0.4,
          [{ runs: [{ text: column.header, size: 10, color: c.navy, bold: true, caps: true, spacing: 120 }] }],
          { rtl, middle: true });
        rect(slide, x + 0.3, top + 0.88, cw - 0.6, 0.006, hex(c.hairline), { rtl });
        const rows = column.bullets || [];
        const rh = (height - headH - 0.18) / Math.max(rows.length, 1);
        rows.forEach((b, j) => {
          const y = top + headH + j * rh;
          textBox(slide, x + 0.3, y, cw - 0.6, rh,
            [{ runs: [{ text: b, size: 12.5, color: c.text }], line: 1.18 }], { rtl, middle: true });
          if (j < rows.length - 1) rect(slide, x + 0.3, y + rh - 0.006, cw - 0.6, 0.005, hex(c.hairline), { rtl });
        });
      });
      footer(slide, d.page, c, rtl);
    },

    quote(slide, d, c, rtl) {
      panel(slide, d, c, rtl);
      chip(slide, d.page, c, rtl);
      textBox(slide, M, 1.24, 2.0, 1.5,
        [{ runs: [{ text: '\u201d', size: 130, serif: true, bold: true, color: c.accent, alpha: 26 }], line: 0.9 }], { rtl });
      const size = (d.text || '').length < 130 ? 28 : 24;
      textBox(slide, M, 2.28, CW, 3.0,
        [{ runs: [{ text: d.text, size: size, serif: true, color: c.text }], line: 1.16 }], { rtl, middle: true });
      rect(slide, M, 5.5, 0.5, 0.045, hex(c.accent), { rtl });
      textBox(slide, M, 5.7, CW, 0.3,
        [{ runs: [{ text: d.label, size: 10, color: c.accent, bold: true, caps: true, spacing: 170 }] }], { rtl });
      footer(slide, d.page, c, rtl);
    },

    stat(slide, d, c, rtl) {
      panel(slide, d, c, rtl);
      head(slide, d.kicker, d.title || '', c, rtl, { page: d.page, icon: d.icon });
      const n = String(d.value || '').length;
      const size = n <= 6 ? 104 : (n <= 9 ? 78 : 62);
      textBox(slide, M, 1.5, CW, 2.2,
        [{ runs: [{ text: d.value, size: size, serif: true, bold: true, color: c.accent }], line: 0.95 }], { rtl });
      rect(slide, M, 3.94, CW, 0.008, hex(c.hairline), { rtl });
      rect(slide, M, 4.24, 0.06, 1.0, hex(c.accent), { rtl });
      textBox(slide, M + 0.3, 4.2, CW - 0.3, 0.6,
        [{ runs: [{ text: d.label, size: 20, color: c.text }], line: 1.1 }], { rtl });
      if (d.note) {
        textBox(slide, M + 0.3, 4.9, CW * 0.82, 0.9,
          [{ runs: [{ text: d.note, size: 13, color: c.muted }], line: 1.22 }], { rtl });
      }
      footer(slide, d.page, c, rtl);
    },

    agenda(slide, d, c, rtl) {
      panel(slide, d, c, rtl);
      head(slide, null, d.title, c, rtl, { page: d.page, icon: d.icon });
      const items = d.items || [];
      const cols = items.length > 5 ? 2 : 1;
      const per = Math.ceil(items.length / Math.max(cols, 1));
      const gap = 0.4, colw = cols === 2 ? (CW - gap) / 2 : CW;
      const rowh = (ZONE_BOT - ZONE_TOP) / Math.max(per, 1);
      items.forEach((item, i) => {
        const col = Math.floor(i / per), row = i % per;
        const x = M + col * (colw + gap);
        const y = ZONE_TOP + row * rowh;
        numDisc(slide, x, y + (rowh - 0.4) / 2, 0.4, String(i + 1).padStart(2, '0'), c, rtl, 11);
        textBox(slide, x + 0.56, y, colw - 0.56, rowh,
          [{ runs: [{ text: item, size: 15, color: c.text }], line: 1.16 }], { rtl, middle: true });
        if (row < per - 1) rect(slide, x + 0.56, y + rowh - 0.006, colw - 0.56, 0.005, hex(c.hairline), { rtl });
      });
      footer(slide, d.page, c, rtl);
    },

    closing(slide, d, c, rtl) {
      panel(slide, d, c, rtl, { artTop: 1.7, artH: 3.4 });
      const dl = (state.deck && state.deck.lang) || 'en';
      const tagline = (state.brand.tagline && state.brand.tagline[dl]) || '';
      pill(slide, M, 1.3, d.kicker || tagline, c, rtl,
        { icon: 'sparkles', fill: c.accent, fg: c.onPanel });
      textBox(slide, M, 1.98, CW, 2.2,
        [{ runs: [{ text: d.title, size: 48, serif: true, bold: true, color: c.text }], line: 1.02 }], { rtl });
      textBox(slide, M, 4.14, CW * 0.94, 0.8,
        [{ runs: [{ text: d.subtitle, size: 16, color: c.muted }], line: 1.2 }], { rtl });

      const bandY = H - 1.16;
      rect(slide, 0, bandY, W, 1.16, hex(c.accent), { rtl });
      const bandText = hex(pal(state.deck && state.deck.theme, false).bg);
      const bandAlign = rtl ? 'right' : 'left';
      textBox(slide, M, bandY + 0.24, CW * 0.6, 0.34,
        [{ runs: [{ text: state.brand.owner, size: 17, serif: true, bold: true, color: bandText, ltr: true }],
           align: bandAlign }], { rtl });
      textBox(slide, M, bandY + 0.62, CW * 0.6, 0.26,
        [{ runs: [{ text: state.brand.copyright, size: 9, color: bandText, alpha: 84, ltr: true }],
           align: bandAlign }], { rtl });
      textBox(slide, W - M - 4.2, bandY + 0.44, 4.2, 0.3,
        [{ runs: [{ text: tagline, size: 11, color: bandText, alpha: 84 }], align: rtl ? 'left' : 'right' }], { rtl });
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
    slide.style.background = hex(c.bg);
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
