type Phase = 'approach' | 'orient' | 'combat' | 'complete';
type Action = { type: 'crusade' | 'prepare' | 'attack' | 'orient'; value: string };
type Tile = {x: number; y: number; face: string; lit: boolean; rotation: number; art?: string; art_rotation?: number};
type Stat = 'cubes' | 'strength' | 'grit' | 'light' | 'fury' | 'health';
type Observation = Record<Stat, number> & {
  phase: Phase; tiles: Tile[]; actions: Action[]; position: [number,number];
  ghost: boolean; truncated: boolean; revision: number; events: {text:string}[];
};
const $ = (id: string) => document.getElementById(id)!;
type OfflineNode = { observation: Observation; next: number[] };
const encounter = document.getElementById('offline-encounter');
const offline: OfflineNode[] | null = encounter ? JSON.parse(encounter.textContent!) : null;
const art = offline ? './assets/private/' : '/assets/private/';
let nodeIndex = 0;
const columns = 'ABCDEFG';
let state: Observation;
let busy = false;
const phases = {
  approach: ['Take an action', 'Spend a hero cube to crusade west from the Entrance or prepare for combat.'],
  orient: ['Orient the room', 'Keep an open edge facing the Entrance. Both orientations connect east and west.'],
  combat: ['Face the Poltergeist', 'Its Defense is 1. Prepare before striking, or resolve the attack at your current Strength.'],
  complete: ['Encounter complete', 'The illustrated encounter has ended. Review your journal or replay the encounter.']
};
function button(text: string, fn: () => void, className = '') {
  const el = document.createElement('button');
  el.textContent = text;
  el.className = className;
  el.onclick = fn;
  return el;
}
function drawBoard() {
  const board = $('board');
  board.replaceChildren();
  for (let y = 0; y < 7; y++) for (let x = 0; x < 7; x++) {
    const t = state.tiles.find(room => room.x === x && room.y === y);
    const pos = columns[x] + (y + 1);
    const move = x === 2 && y === 6 && state.actions.find(a => a.type === 'crusade');
    const el = move ? button('', () => submit(move)) : document.createElement('div');
    el.className = 'cell' + (t ? ' tile' : '') + (move ? ' available' : '');
    const name = t?.face || 'Crypt';
    const paladin = state.position[0] === x && state.position[1] === y;
    el.title = pos + ' · ' + name + (paladin ? ' · Paladin' : '');
    el.setAttribute('aria-label', el.title + (move ? ' · Crusade west' : ''));
    if (t) {
      const faces: Record<string, string> = {'Entrance':'tile-entrance.png','Poltergeist':'tile-poltergeist.png',
                    'Dark':'tile-dark.png','Armory':'tile-armory-dark.png','Starting pit':'tile-starting-pit.png'};
      const file = t.art ?? faces[name];
      const face = document.createElement('div');
      face.className = 'face ' + (t.lit ? 'lit' : 'dark');
      if (file) face.style.backgroundImage = 'url(' + art + file + ')';
      face.style.transform = 'rotate(' + (t.art_rotation ?? t.rotation) + 'deg)';
      el.append(face);
      if (name === 'Armory' || name === 'Starting pit') {
        const symbol = document.createElement('span');
        symbol.className = 'glyph'; symbol.textContent = name === 'Armory' ? '⚔' : '◉';
        face.style.backgroundColor = '#574453'; symbol.className += ' fallback'; el.prepend(symbol);
      }
      if (move) { const mark = document.createElement('span'); mark.className = 'target'; mark.textContent = '◇'; el.append(mark); }
    }
    if (state.ghost && x === 2 && y === 6) addToken(el, 'enemy-poltergeist.png', 'Poltergeist', 'ghost');
    if (paladin) addToken(el, 'paladin.png', 'Paladin', 'hero');
    board.append(el);
  }
}
function addToken(el: HTMLElement, file: string, name: string, cls: string) {
  const token = document.createElement('span');
  token.className = 'token ' + cls;
  token.textContent = name[0];
  const image = document.createElement('img');
  image.alt = name; image.src = art + file;
  image.onload = () => token.replaceChildren(image);
  el.append(token);
}
function render() {
  drawBoard();
  const [title, hint] = phases[state.phase];
  $('phase').textContent = title; $('hint').textContent = hint;
  const stats = $('stats'); stats.replaceChildren();
  for (const [k, label] of [['cubes','Hero cubes'],['strength','Strength'],['grit','Grit'],['light','Light'],['fury','Fury'],['health','Health']]) {
    const el = document.createElement('div');
    const value = document.createElement('b'); value.textContent = String(state[k as Stat]);
    const caption = document.createElement('span'); caption.textContent = label;
    el.append(value, caption); stats.append(el);
  }
  const actions = $('actions'); actions.replaceChildren();
  const captions = {crusade:'Crusade west · C7',prepare:'Prepare  +1 Strength',attack:'Resolve attack'};
  for (const a of state.actions) {
    const title = a.type === 'orient' ? 'Orient ' + a.value + '°' : captions[a.type];
    actions.append(button(title, () => submit(a), a.type === 'prepare' ? 'secondary' : 'primary'));
  }
  if (state.truncated) actions.append(button('Replay encounter', () => submit(null), 'primary'));
  $('events').replaceChildren(...state.events.map(e => {
    const li = document.createElement('li'); li.textContent = e.text; return li;
  }));
}
async function refresh() {
  if (offline) {
    state = offline[nodeIndex].observation;
    render();
    return;
  }
  const response = await fetch('/api/table');
  if (!response.ok) throw Error('Table unavailable');
  state = await response.json(); render();
}
async function submit(action: Action | null) {
  if (busy || !state) return;
  if (offline) {
    nodeIndex = action ? offline[nodeIndex].next[state.actions.indexOf(action)] : 0;
    await refresh();
    return;
  }
  busy = true;
  try {
    const response = await fetch(action ? '/api/action' : '/api/reset', {
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action,revision:state.revision})
    });
    if (!response.ok) { await refresh(); throw Error('The table changed. Review the current decision.'); }
    state = await response.json(); $('status').textContent = ''; render();
  } catch (e) { $('status').textContent = e instanceof Error ? e.message : 'Table unavailable'; }
  finally { busy = false; }
}
for (const [id, labels] of [['coords', [...columns]], ['rows', [...'1234567']]] as const) {
  for (const label of labels) { const span = document.createElement('span'); span.textContent = label; $(id).append(span); }
}
for (const id of ['factionTab','tableTab','guideTab']) $(id).onclick = () => {
  const factions = id === 'factionTab';
  const guide = id === 'guideTab';
  $('factions').hidden = !factions; $('encTitle').hidden = factions;
  $('guide').hidden = !guide; $('play').hidden = factions || guide; $('journal').hidden = factions || guide;
  for (const tab of ['factionTab','tableTab','guideTab']) $(tab).setAttribute('aria-pressed', String(tab === id));
};
const portrait = document.querySelector<HTMLImageElement>('#play .portrait')!;
portrait.onerror = () => { portrait.hidden = true; };
if (portrait.complete && !portrait.naturalWidth) portrait.hidden = true;
$('restart').onclick = () => {
  const factions = !$('factions').hidden;
  $('dialog').querySelector('h2')!.textContent = factions ? 'Restart this practice position?' : 'Restart this encounter?';
  $('dialog').querySelector('p')!.textContent = factions ? 'Return this faction to its opening practice position.' : 'Return the Paladin to the Entrance.';
  $('confirm').textContent = factions ? 'Restart position' : 'Restart encounter';
  ($('dialog') as HTMLDialogElement).showModal();
};
$('cancel').onclick = () => ($('dialog') as HTMLDialogElement).close();
$('confirm').onclick = () => { ($('dialog') as HTMLDialogElement).close(); if (!$('factions').hidden) resetFactions(); else submit(null); };
refresh().catch(() => { $('phase').textContent = 'Table unavailable'; $('hint').textContent = 'Restart the local Python server and refresh this page.'; });
