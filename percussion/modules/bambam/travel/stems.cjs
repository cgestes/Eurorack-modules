// Capture the 64 HP player's signals immediately before the final Side filter.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const player = path.resolve(__dirname, '../../../prototypes/bambam-widths.html');
const src = fs.readFileSync(player, 'utf8').split('<script id="synth">')[1].split('</script>')[0];
const hook = 'let s=highPass[0]*shifted[j];';
assert.equal(src.split(hook).length, 2, 'Review the Side filter tap in spread()');
const tapped = src.replace(hook, 'if(arguments[4]) return shifted.slice(half,half+n);' + hook);
const {render, renderMix, patchAt, spread, highPass, rate} =
  Function(tapped + ';return {render, renderMix, patchAt, spread, highPass, rate}')();
assert.equal(rate, 48000);
const kernel = Float64Array.from([...highPass.slice(1).reverse(), ...highPass]);

function capture(p) {
  const original = renderMix(p, {cycle:true, captureLayers:true});
  // Muting one return leaves the other bus's SAG detector and the dry path intact.
  const dry = render({...p, bypass:true, muteGrind:true});
  const fold = render({...p, muteGrind:true});
  const grind = render({...p, bypass:true});
  const raw = x => spread(x.send, p.stereo[1], x.unison, x.localSide, true);
  const drySide = raw(dry);
  const wetSide = x => raw(x).map((v, j) => v - drySide[j]);
  const n = original.audio.length;
  assert(original.send.every((v, j) => Math.abs(v - fold.send[j] - grind.send[j]) < 1e-6));
  const parts = [original.audio, original.side, fold.send, grind.send, drySide, wetSide(fold), wetSide(grind)];
  assert(parts.every(x => x.length === n));
  return {parts, wide:original.wide, taps:original.taps, dryMid:dry.audio};
}

const slots = [165, 167, 180];
module.exports = {capture, kernel, patchAt, rate, slots};

// The original four-hit listening sheet uses these files in a temporary directory.
if (require.main === module) {
  fs.writeFileSync('kernel', Buffer.from(kernel.buffer));
  const presets = slots.map(i => {
    const p = patchAt(i - 1);
    const {parts} = capture(p);
    fs.writeFileSync(i+'.raw', Buffer.concat(parts.map(x => Buffer.from(x.buffer, x.byteOffset, x.byteLength))));
    return {i, name:p.name, bpm:p.bpm, n:parts[0].length, gap:p.b[1], width:p.stereo[0]};
  });
  process.stdout.write(JSON.stringify(presets));
}
