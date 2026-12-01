const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const a = src.indexOf('function soundCheck(');
const body = src.slice(a, src.indexOf('\n}\n', a) + 3);
const hm = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const S0 = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const off = JSON.parse(fs.readFileSync(process.argv[5], 'utf8'));
function run(packages, label, running) {
  const sound = Object.assign({}, S0, { packages, mods: {}, official: off });
  const L = { plan: [], base: {}, hm: { on: {}, opts: {} } };
  L.state = { sound, game_running: !!running };
  const f = new Function('L', 'hmOf', 'esc', 'titleOf', 'changed', body + '\nreturn soundCheck();');
  const r = f(L, (id) => (id === 'sound-heap' ? hm : null), String, (x) => x, () => true);
  console.log('--', label, '\n  ', r.html.replace(/<[^>]+>/g, '') + (r.over ? `\n   [over: need ${r.need}, fixable ${r.fixable}, by ${r.by.join(', ')}]` : ''));
}
run([{ kind: 'other', title: 'fan level', m: { music: 0, players: {}, stage: 43008, boss: 0 } }], 'no DLC, fan level 43 KB boss voices');
run([{ kind: 'other', title: 'fan level', m: { music: 0, players: {}, stage: 100000, boss: 0 } }], 'fan level 100 KB boss voices', true);
run([{ kind: 'other', title: 'Boss rush', m: { music: 0, players: {}, stage: 61440, boss: 0 } }], 'chapter with 3 boss clones (61 KB)');
run([{ kind: 'music', title: 'tiny', m: { music: 0x4E7800 + 20000, players: {}, stage: 0, boss: 0 } }], 'track 20 KB over the reference');
run([{ kind: 'official', title: 'Music Pack 1 (repacked)', m: { music: 12000000, players: {}, stage: 0, boss: 0 } }], 'repacked Konami pack, 12 MB track');
run([{ kind: 'official', title: 'Music Pack 1', m: { music: 0x4E7800, players: { MARIA: 997376 }, stage: 43008, boss: 0 } }], 'Konami pack as shipped');
run([{ kind: 'other', title: 'fan hero +15 KB', m: { music: 0, players: { F: 1521664 + 15000 }, stage: 0, boss: 0 } }], 'fan hero 15 KB over Charlotte');
run([{ kind: 'other', title: 'fan hero +70 KB', m: { music: 0, players: { F: 1521664 + 70000 }, stage: 0, boss: 0 } }], 'fan hero 70 KB over Charlotte');
run([{ kind: 'official', title: 'Broken pack', m: null }], 'unreadable installed package');
