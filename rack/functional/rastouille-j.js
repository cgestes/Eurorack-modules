/* Rastouille J, the passive 12 HP alternative to X. The gesture controller, vector mapping and loop
   recorder come from the standalone study. Only the rack controls and the cable connections live here. */
(() => {
'use strict';

const CSS = `
html,body,main,.mainGrid,#rack,#hardware{display:block;width:100%;height:100%;margin:0;padding:0;border:0;border-radius:0;overflow:hidden;background:#101112;filter:none}
header,#variant,#rack>.row,#desk,.bottom,#fits{display:none!important}
#rack{position:relative;color:#f7f5eb;user-select:none;-webkit-user-select:none}
#hardware{touch-action:none}
#strip,#z{position:absolute;display:flex;align-items:center;justify-content:center;left:4%;width:92%;gap:1vw;background:#101112}
#strip{top:10.8%;height:6.4%}
#strip button{display:block;min-width:0;flex:auto;min-height:0;padding:0 .7vw;font:700 5.3vw/1 "DIN Condensed","Arial Narrow",sans-serif;
  letter-spacing:.03em;height:94%;border-radius:1.6vw;border:.35vw solid #a68a54;background:#19191b;color:#f2c168}
#strip button[aria-pressed=true]{color:#111;background:#f2c168}
#strip #record.rec{color:#fff;background:#a73721;border-color:#ff997d}
#z{top:63.6%;height:6.4%;left:10%;width:80%;gap:2vw;border-radius:2vw;font:700 5vw/1 "DIN Condensed","Arial Narrow",sans-serif}
#z input{min-width:0;flex:1;-webkit-appearance:none;appearance:none;background:transparent;height:100%;margin:0;touch-action:none}
#z input::-webkit-slider-runnable-track{background:linear-gradient(90deg,#786344 49%,#fff 49% 51%,#786344 51%);height:1.5vw}
#z input::-webkit-slider-thumb{-webkit-appearance:none;width:8vw;height:8vw;background:#f2c168;border-radius:50%;margin-top:-3.25vw}
#z input::-moz-range-track{background:#786344;height:1.5vw}
#z input::-moz-range-thumb{width:8vw;height:8vw;background:#f2c168;border-radius:50%}
#z output{width:15vw;text-align:center;color:#f2c168;font-size:4vw}
.share{position:absolute;pointer-events:none;display:grid;place-items:center;width:10vw;height:10vw;border-radius:50%;
  font:700 6vw/1 "DIN Condensed","Arial Narrow",sans-serif;background:#101112;border:.48vw solid currentColor}
#bankBtn{position:absolute;top:74%;left:33%;width:34%;min-height:0;height:9.6%;font:700 5.2vw/1 'DIN Condensed',sans-serif;color:#f2c168;background:#151617;border:1px solid #aa8748;padding:0;border-radius:1vw}
#bankBtn i{position:absolute;bottom:0;left:0;height:1.5vw;background:#f2c168}
body.menu #rack{display:grid;align-items:center;background:#102525}
body.menu #rack>:not(#loopbox){display:none!important}
body.menu #loopbox{width:100%;height:100%;max-height:100vh;overflow-y:auto;overscroll-behavior:contain;border-radius:0;padding:16px;box-sizing:border-box}
body.menu #loopbox .loophead{font-size:13px}
body.menu #loopbox #timecode{order:3;flex-basis:100%}
body.menu #loopbox .transport{grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}
body.menu .transport label{grid-column:span 2;font-size:12px}
body.menu .transport label:nth-child(n+4){grid-column:span 3}
body.menu #loopbox :is(select,input,button){font-size:13px;min-height:36px}
body.menu #loopbox #dub button{width:34px}
body.menu #loopbox #slot{width:84px}
body.menu #loopbox .bank{margin:4px 0}
body.menu #loopbox #note{font-size:13px}
body.menu #loopbox .looprow{gap:7px}
body.menu #loopbox #transportMini{display:flex;gap:7px;margin-bottom:12px}
body.menu #transportMini button{flex:1}
body.menu #transportMini #take.rec{background:#a73721}
`;

function mount(api) {
  const { el, ready } = RACK.embed('rastouille-j', { css: CSS });
  let controller, last, gone = false, linked = false, saved = '';
  let hideMenu = () => {};
  let levels = [.25, .25, .25, .25];
  function layout() {
    const next = !!api.parent();
    el.hidden = !next || RACK.state.view !== 'play';
    if (el.hidden) hideMenu();
    if (linked && !next && last?.mode !== 'live') controller?.reset();
    linked = next;
  }
  ready.then(win => {
    if (gone) return;
    controller = win.rastouilleJ;
    const doc = win.document, panel = doc.getElementById('rack');
    // These are virtual shortcuts for the main module menu. CV jacks are rack buttons over the drawing.
    panel.insertAdjacentHTML('beforeend', `
      <div id="strip">
        <button id="map" title="Switch between Vector and Direct"></button>
        <button id="axes" title="Change the fourth control and clear the loop"></button>
        <button id="latch" title="Freeze or release the gesture (Space)">HOLD</button>
        <button id="record" title="Record up to 128 seconds, play, then stop"></button>
      </div>
      <button id="bankBtn" title="Length, clock, playback, overdub and memory">LOOP<i></i></button><label id="z">Z <input id="rotate" type="range" min="-100" max="100" step="1" aria-label="Twist"
        title="Twist with Q and E or the wheel. Double-click to centre."><output id="angle"></output></label>`);
    const get = id => doc.getElementById(id);
    const box = get('loopbox');
    box.hidden = true;
    panel.append(box);
    get('closeLoop').hidden = false;
    // Keep the controller frame alive while moving it into the browser's
    // top layer. The menu stays readable even when the rack fits a phone.
    box.querySelector('.looprow').insertAdjacentHTML('beforebegin',
      '<div id="transportMini"><button id="take"></button><button id="pause"></button></div>');
    get('take').onclick = () => controller.loop();
    get('pause').onclick = () => controller.hold();
    const previousStyle = el.getAttribute('style') || '';
    function openMenu(on) {
      if (on === !box.hidden) return;
      box.hidden = !on;
      doc.body.classList.toggle('menu', on);
      get('bankBtn').setAttribute('aria-expanded', String(on));
      if (on) {
        el.setAttribute('popover','manual');
        el.style.cssText = 'position:fixed;inset:0;margin:auto;padding:0;width:min(460px,96vw);height:min(505px,94dvh);border:1px solid #6f9488;border-radius:14px;box-shadow:0 12px 45px #000a,0 0 0 100vmax #04161299';
        el.showPopover();
        get('closeLoop').focus();
      } else {
        if (el.matches(':popover-open')) el.hidePopover();
        el.removeAttribute('popover');
        el.style.cssText = previousStyle;
      }
    }
    function outside(e) {
      if (!box.hidden && e.target !== el) openMenu(false);
    }
    function escape(e) { if(e.key==='Escape') openMenu(false); }
    document.addEventListener('pointerdown', outside, true);
    document.addEventListener('keydown', escape, true);
    hideMenu = (dispose = false) => {
      openMenu(false);
      if (dispose) {
        document.removeEventListener('pointerdown', outside, true);
        document.removeEventListener('keydown', escape, true);
      }
    };
    get('bankBtn').onclick = () => openMenu(box.hidden);
    get('closeLoop').onclick = () => openMenu(false);
    win.addEventListener('keydown', e => { if (e.key === 'Escape') openMenu(false); });
    const lights = [0, 1, 2, 3].map(i => {
      const l = doc.createElement('span');
      l.textContent = i + 1;
      l.className = 'share';
      l.style.cssText = `left:${i % 2 ? 87 : 3}%;top:${i > 1 ? 56.8 : 22.4}%`;
      panel.append(l);
      return l;
    });
    function update(state) {
      if (gone) return;
      last = state;
      const { vector, four, hold, mode, position } = state;
      const text = (id, value) => { if (get(id).textContent !== value) get(id).textContent = value; };
      text('map', vector ? 'VECTOR' : 'DIRECT');
      text('take',get('loop').textContent);
      text('pause',get('hold').textContent);
      get('take').classList.toggle('rec',mode==='record');
      get('pause').setAttribute('aria-pressed',hold);
      text('axes', four ? '4D' : '3D');
      get('latch').setAttribute('aria-pressed', hold);
      text('record', mode === 'armed' || get('loop').textContent === 'Cancel' ? 'CANCEL' : mode === 'record' ? 'PLAY' : mode === 'play' ? 'STOP' : 'REC');
      text('latch', mode === 'play' && hold ? 'RUN' : 'HOLD');
      get('bankBtn').firstChild.nodeValue = state.writing ? 'DUB' : 'LOOP';
      get('bankBtn').querySelector('i').style.width = (state.progress * 100) + '%';
      get('bankBtn').style.top = four ? '88.5%' : '74%';
      get('bankBtn').style.height = four ? '5.2%' : '9.6%';
      get('record').classList.toggle('rec', mode === 'record');
      get('record').setAttribute('aria-pressed', mode === 'play');
      get('rotate').value = Math.round(position[2] * 100);
      text('angle', Math.round(position[2] * 45) + '°');
      lights.forEach((l, i) => {
        const amount = Math.abs(state.levels[i]);
        l.style.background = amount > .45 ? '#f2c168' : '#101112';
        l.style.color = amount > .45 ? '#101112' : '#f7f5eb';
        l.style.boxShadow = '0 0 0 ' + (amount * 1.5) + 'vw #f2c168';
      });
      levels = state.levels;
      if (linked) api.parent()?.view.drive(levels);
    }
    // A held gesture travels in a share link. Only an explicit Save writes gesture frames to IndexedDB.
    function snapshot() {
      const { vector, four, hold, position } = last;
      return { vector, four, hold, position: position.map((n, i) => hold || i === 2 ? +n.toFixed(4) : 0) };
    }
    function remember() {
      if (gone || !last || last.mode !== 'live') return;
      const value = snapshot(), next = JSON.stringify(value);
      if (next === saved) return;
      saved = next;
      api.set('stick', value);
    }
    get('map').onclick = controller.toggleMap;
    get('axes').onclick = controller.togglePad;
    get('latch').onclick = controller.hold;
    get('record').onclick = controller.loop;
    get('rotate').oninput = e => controller.twist(+e.target.value / 100);
    get('rotate').ondblclick = () => { controller.twist(0); remember(); };
    get('hardware').addEventListener('wheel', e => {
      e.preventDefault();
      controller.twist(last.hand[2] - Math.sign(e.deltaY) * (e.shiftKey ? .01 : .05));
      remember();
    }, { passive: false });
    for (const type of ['pointerup', 'pointercancel', 'click', 'keyup', 'change', 'blur']) win.addEventListener(type, remember);
    layout();
    controller.connect(api.get('stick', null), update);
    saved = JSON.stringify(snapshot());
  });
  return { el, ready, layout, audioFrame(t, pulse, reset) {
      const current = controller?.audioFrame(t, pulse, reset);
      if (current && linked) {
        levels = current;
        api.parent()?.view.drive(levels);
      }
    }, tick: () => controller?.tick(), get levels() { return levels; },
    dispose() { gone = true; hideMenu(true); controller?.disconnect(); } };
}

// Four test voices through Doseur, each VCA driven by one output of a unity-gain CV channel.
// Order keeps the cables to the left of the player's hand.
const exampleName = 'Rastouille J · Drum mix';
function example() {
  const voices = [['kick', 'o0'], ['bongo', 'o0'], ['bongo', 'o1'], ['bongo', 'o2']];
  // Pick a layout once. Resizing or sharing a rack never moves a module the player placed.
  const compact = innerWidth < 1260;
  const rows = compact ? [
    [['bongo', 'bongo-fury', 0], ['mod', 'rastouille', 8], ['stick', 'rastouille-j', 24]],
    [['kick', 'clonk', 0], ['vca', 'doseur-cv', 12], ['mix', 'doseur', 20]],
  ] : [
    [['kick', 'clonk', 0], ['bongo', 'bongo-fury', 12], ['vca', 'doseur-cv', 20],
      ['mix', 'doseur', 28], ['mod', 'rastouille', 38], ['stick', 'rastouille-j', 54]],
  ];
  return {
    name: exampleName, rows: rows.length, hp: compact ? 36 : 66,
    items: rows.flatMap((list, row) => list.map(([u, id, x]) => ({ u, id, x, row }))),
    ctl: {
      mix: { vol1: .78, vol2: .76, vol3: .76, vol4: .76, phones: .68 },
      mod: { patch: 2, panel: { sel: 0, ch: voices.map((_,i) =>
        [0,0,1,.5,0, 4,0,i,0,100,0,0,0,0, 0,0,0,0,4,1,4095]) } },
    },
    cables: voices.flatMap((a, i) => [
      { a, b: ['mix', 'in' + (i+1) + 'L'], c: i+4 },
      { a: ['mod', 'out' + (i+1)], b: ['vca', 'vca' + (i+1)], c: i },
    ]),
  };
}

RACK.engine('rastouille-j', {
  hint: 'Rastouille J goes directly right of Rastouille. Drag the stick, tap to hold, turn Z with the wheel or Q/E. Tap Vector for Direct, 3D for pressure and REC to loop. LOOP opens timing, axis overdub and 12 local slots.',
  jacks: () => [5, 6].map((n, i) => ({ id: 'cv' + n, x: i ? 49.3 : 11.3, y: 101, dir: 'in', label: 'CV ' + n })),
  mount, example, exampleName,
  audio(api) {
    const host = api.parent()?.audio;
    return host ? { in: host.expander, out: {}, plugged: host.plugged, tick: api.view.tick, dispose() {} } : null;
  },
});
})();
