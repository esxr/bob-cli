// clone-ux read-back: paste as use_figma code (read only; it changes nothing).
// Edit the constants, run it, then save the result with figma/scripts/grab_result.py and run check.py on it.
// use_figma refuses a return over 48,000 bytes, so a long page comes back in parts: the call reads the top-level
// children of PAGES (page.children, all PAGES in order as one index) from FR[0] and stops before BUDGET bytes. The
// return's `next` is the index the next call starts at (null when the last child is read), `childTotal` the count.
// Set FR to [next, 1e9], run again, save each part (read-1.json, read-2.json, ...), and pass every part to check.py,
// which merges them and fails when one is missing. For a map with more cards than one return holds, page the cards
// with SLICE as well. A child that alone passes BUDGET comes back as an error line with its size: split that frame.
const PAGES = ['__MAP_PAGE__'];       // page ids ("55:2") or exact names; add the owner's page if annotations sit there
const ID_RE = /\b[A-Z]\d{3}\b/g;      // the census id form (A012, L019); keep it the same in check.py --id-re
const SLICE = [0, 1e9];               // card index range for paging a big map
const FR = [0, 1e9];                  // page.children index range for this call: the start is the last return's `next`
const BUDGET = 44000;                 // bytes of rows one call returns: under the 48,000 cap, with room for the rest

const ids = s => [...new Set(String(s || '').match(ID_RE) || [])];
const top = n => { let p = n; while (p.parent && p.parent.type !== 'PAGE') p = p.parent; return p; };
// the bytes a row adds to the JSON return: UTF-8, a quote or backslash escaped, a control character as \u00XX, plus ';'
const size = s => { let b = 1; for (const ch of s) { const c = ch.codePointAt(0); b += c === 34 || c === 92 ? 2 : c < 32 ? 6 : c < 128 ? 1 : c < 2048 ? 2 : c < 65536 ? 3 : 4; } return b; };
const linkOf = async t => {
  try {
    for (const s of t.getStyledTextSegments(['hyperlink'])) {
      const h = s.hyperlink;
      if (!h) continue;
      if (h.type === 'NODE') return h.value;
      const m = /node-id=([0-9]+[-:][0-9]+)/.exec(h.value || '');
      if (m) return m[1].replace('-', ':');
    }
  } catch (e) { /* mixed or no text */ }
  return '';
};

const out = { pages: [], frames: [], ann: [], cards: [], notes: 0, rx: [], errors: [], next: null, childTotal: 0 };
const seenAnn = new Set(), seenFrames = new Set();
let cardIndex = 0, seq = 0, used = 0, taken = 0;
for (const key of PAGES) {
  const page = figma.root.children.find(p => p.id === key || p.name === key);
  if (!page) { out.errors.push('no page ' + key); continue; }
  await page.loadAsync();
  out.pages.push(page.id + '|' + page.name);
  out.childTotal += page.children.length;
  for (const f of page.children) {
    const i = seq++;
    if (i < FR[0] || i >= FR[1] || out.next !== null) continue;
    // one top-level child into its own rows, kept only when they fit in this call's BUDGET
    const part = { frames: [], ann: [], cards: [], rx: [], notes: 0 }, ci = cardIndex;
    seenFrames.add(f.id); part.frames.push(f.id + '|' + f.name.replace(/[|;]/g, ' '));
    const all = [f].concat('findAll' in f ? f.findAll(() => true) : []);
    for (const n of all) {
      if ('annotations' in n && n.annotations && n.annotations.length) {
        const text = n.annotations.map(a => (a.labelMarkdown || a.label || '')).join(' ');
        const got = ids(text);
        if (got.length) { seenAnn.add(n.id); part.ann.push(n.id + '|' + top(n).name.replace(/[|;]/g, ' ') + '|' + got.join(',')); }
      }
      if (n.type === 'TEXT' && /^Note: /.test(n.name)) part.notes++;
      if ('reactions' in n && n.reactions && n.reactions.length) {
        for (const r of n.reactions) {
          const acts = r.actions || (r.action ? [r.action] : []);
          for (const a of acts) {
            if (!a || !a.destinationId) continue;
            const d = await figma.getNodeByIdAsync(a.destinationId);
            const t = r.trigger || {};
            part.rx.push(top(n).name.replace(/[|;>@]/g, ' ') + '>' + (d ? top(d).name.replace(/[|;>@]/g, ' ') : '?' + a.destinationId)
              + '@' + (t.type || '?') + ':' + ((t.keyCodes || []).join('+')));
          }
        }
      }
    }
    const cards = all.filter(n => /^card\s+[A-Z]\d{3}\b/i.test(n.name));
    for (const c of cards) {
      const ix = cardIndex++;
      if (ix < SLICE[0] || ix >= SLICE[1]) continue;
      const cid = (ids(c.name)[0] || '');
      // the card's link is a ?node-id= URL in its text (use_figma refuses setPluginData; NODE hyperlinks on nested
      // nodes threw "Invalid hyperlink target node specified" on 17 Nov 2026 and rolled the whole write back)
      let target = '';
      if ('findAll' in c) {
        for (const t of c.findAll(x => x.type === 'TEXT')) { target = await linkOf(t); if (target) break; }
      }
      let ok = 0, same = 0;
      if (target) {
        const node = await figma.getNodeByIdAsync(target);
        if (node) {
          ok = 1;
          const a = 'annotations' in node ? (node.annotations || []) : [];
          const got = ids(a.map(x => (x.labelMarkdown || x.label || '')).join(' '));
          same = got.includes(cid) ? 1 : 0;
          // a target on another page (an owner's frames): record its annotation and its frame here, so one read of
          // the map page covers it; a whole-page findAll of a big traced page (~1M nodes) fails and rolls back
          const tf = top(node);
          if (!seenFrames.has(tf.id)) { seenFrames.add(tf.id); part.frames.push(tf.id + '|' + tf.name.replace(/[|;]/g, ' ') + '|other page'); }
          if (got.length && !seenAnn.has(node.id)) { seenAnn.add(node.id); part.ann.push(node.id + '|' + tf.name.replace(/[|;]/g, ' ') + '|' + got.join(',')); }
        }
      }
      part.cards.push(c.id + '|' + cid + '|' + target + '|' + ok + '|' + same);
    }
    const bytes = ['frames', 'ann', 'cards', 'rx'].reduce((s, k) => s + part[k].reduce((b, x) => b + size(x), 0), 0);
    if (taken && used + bytes > BUDGET) { out.next = i; cardIndex = ci; continue; }  // this child starts the next call
    if (bytes > BUDGET) {  // too big for any call alone: its frame line and an error, so check.py fails on it
      out.errors.push('child ' + i + ' ' + f.id + ' alone returns ' + bytes + ' bytes, over BUDGET ' + BUDGET + ': split that frame');
      part.ann = []; part.cards = []; part.rx = []; part.frames = part.frames.slice(0, 1);
    }
    for (const k of ['frames', 'ann', 'cards', 'rx']) out[k].push(...part[k]);
    out.notes += part.notes; used += bytes; taken++;
  }
}
if (out.next === null && FR[1] < seq) out.next = FR[1];
out.cardTotal = cardIndex;
return {
  pages: out.pages, errors: out.errors, notes: out.notes, cardTotal: out.cardTotal,
  from: FR[0], next: out.next, childTotal: out.childTotal,
  frames: out.frames.join(';'), ann: out.ann.join(';'), cards: out.cards.join(';'), rx: out.rx.join(';'),
  counts: { frames: out.frames.length, ann: out.ann.length, cards: out.cards.length, rx: out.rx.length },
};
