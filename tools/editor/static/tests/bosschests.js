// Level check: more than one boss chest (treasureBox style 4) in a difficulty. The game's chest setup (0x823A8B58)
// takes the boss-chest slot only while it is empty, so only the first one is ever shown (ONLINE_COOP_REPORT_2026-12-04
// section 9). Run on a freshly loaded editor page; it needs no level (it calls the check on made-up placements):
//   await (await fetch('/static/tests/bosschests.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  for (let k = 0; k < 200 && !S.ready; k++) await new Promise((r) => setTimeout(r, 100));
  try {
    const all = () => true;
    const chest = (style, x, flags = 0) => ({ name: 'treasureBox', x, y: 1247, flags, params: style.toString(16).padStart(8, '0') + '00000000' });
    const q = (gimmicks) => ({ enemies: [], gimmicks, spawners: [], players: [] });
    const dup = (notes) => notes.filter((t) => /boss chests/.test(t));
    ok('one boss chest: no warning', dup(bossStageNotes(q([chest(4, 2526)]), all, 'Normal')).length === 0);
    ok('other styles do not count', dup(bossStageNotes(q([chest(4, 2526), chest(3, 2526), chest(6, 900)]), all, 'Normal')).length === 0);
    const two = dup(bossStageNotes(q([chest(2, 100), chest(4, 2526), chest(4, 2526)]), all, 'Hard'));
    ok('two boss chests: one warning naming the first and the mode', two.length === 1 && /^Hard mode has 2 boss chests/.test(two[0]) &&
       /first at x 2526, y 1247/.test(two[0]) && /contents are never given/.test(two[0]), two);
    const three = dup(bossStageNotes(q([chest(4, 10), chest(4, 20), chest(4, 30)]), all, 'Normal'));
    ok('three: counted, first by list order', three.length === 1 && /has 3 boss chests/.test(three[0]) && /first at x 10,/.test(three[0]), three);
    // a chest that is off in this session (the filter says no) doesn't count
    const onlyFirst = (f) => f === 0;
    ok('session filter applies', dup(bossStageNotes(q([chest(4, 10, 0), chest(4, 20, 1)]), onlyFirst, 'Normal')).length === 0);
  } catch (err) {
    ok('exception', false, err.stack);
  }
  return out;
})();
