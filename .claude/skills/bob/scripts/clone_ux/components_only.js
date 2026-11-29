// Components-only check for a parallel clone-ux rebuild (references/clone-ux-parallel.md, "The components rule").
// Read-only use_figma call. Set CFG above this file:
//   const CFG = { page: '<App> rebuild', comps: '<App> components', only: ['view@1920', ...] /* optional */ };
// For each top-level frame on CFG.page it walks the tree and counts:
//   loose  = visible nodes that are neither an INSTANCE nor inside one (the frame itself and plain
//            auto-layout FRAMEs that only hold instances are allowed: no fills, strokes, effects or text)
//   foreign = instances whose main component is not on CFG.comps (or is remote and not from that page)
// Returns one line per frame: "name|instances|loose|foreign|firstLooseIds" and a total line.
// Pass bar: loose == 0 and foreign == 0 on every frame.
const page = figma.root.children.find((p) => p.name === CFG.page);
const comps = figma.root.children.find((p) => p.name === CFG.comps);
if (!page || !comps) return `missing page: ${!page ? CFG.page : CFG.comps}`;
await page.loadAsync();
await comps.loadAsync();
const compIds = new Set(comps.findAllWithCriteria({ types: ['COMPONENT', 'COMPONENT_SET'] }).map((n) => n.id));
const bare = (n) => n.type === 'FRAME' && !n.fills?.length && !n.strokes?.length && !n.effects?.length;
const out = [];
let T = [0, 0, 0];
for (const f of page.children) {
  if (CFG.only && !CFG.only.includes(f.name)) continue;
  let inst = 0, loose = 0, foreign = 0;
  const firstLoose = [];
  const walk = async (n) => {
    if (!n.visible) return;
    if (n.type === 'INSTANCE') {
      inst++;
      const mc = await n.getMainComponentAsync();
      const home = mc && (mc.parent?.type === 'COMPONENT_SET' ? mc.parent.id : mc.id);
      if (!mc || !(compIds.has(mc.id) || compIds.has(home))) foreign++;
      return; // contents of an instance belong to its component
    }
    if (n !== f && !bare(n) && n.type !== 'GROUP') { loose++; if (firstLoose.length < 5) firstLoose.push(n.id); }
    if ('children' in n) for (const c of n.children) await walk(c);
  };
  await walk(f);
  T = [T[0] + inst, T[1] + loose, T[2] + foreign];
  out.push(`${f.name}|${inst}|${loose}|${foreign}|${firstLoose.join(',')}`);
}
out.push(`TOTAL|${T[0]}|${T[1]}|${T[2]}|${T[1] === 0 && T[2] === 0 ? 'PASS' : 'FAIL'}`);
return out.join('\n');
