"use strict";
const $ = (id) => document.getElementById(id);
const art = '/assets/private/';
const columns = 'ABCDEFG';
let state;
let busy = false;
const phases = {
    approach: ['Take an action', 'Spend a hero cube to crusade west from the Entrance or prepare for combat.'],
    orient: ['Orient the room', 'Keep an open edge facing the Entrance. Both orientations connect east and west.'],
    combat: ['Face the Poltergeist', 'Its Defense is 1. Prepare before striking, or resolve the attack at your current Strength.'],
    complete: ['Encounter complete', 'The illustrated encounter has ended. Review your journal or replay the encounter.']
};
function button(text, fn, className = '') {
    const el = document.createElement('button');
    el.textContent = text;
    el.className = className;
    el.onclick = fn;
    return el;
}
function drawBoard() {
    const board = $('board');
    board.replaceChildren();
    for (let y = 0; y < 7; y++)
        for (let x = 0; x < 7; x++) {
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
                const faces = { 'Entrance': 'tile-entrance.png', 'Poltergeist': 'tile-poltergeist.png',
                    'Dark': 'tile-dark.png', 'Armory': 'tile-armory-dark.png', 'Starting pit': 'tile-starting-pit.png' };
                const file = faces[name];
                const face = document.createElement('div');
                face.className = 'face ' + (t.lit ? 'lit' : 'dark');
                if (file)
                    face.style.backgroundImage = 'url(' + art + file + ')';
                face.style.transform = 'rotate(' + t.rotation + 'deg)';
                el.append(face);
                if (name === 'Armory' || name === 'Starting pit') {
                    const symbol = document.createElement('span');
                    symbol.className = 'glyph';
                    symbol.textContent = name === 'Armory' ? '⚔' : '◉';
                    face.style.backgroundColor = '#574453';
                    symbol.className += ' fallback';
                    el.prepend(symbol);
                }
                if (move) {
                    const mark = document.createElement('span');
                    mark.className = 'target';
                    mark.textContent = '◇';
                    el.append(mark);
                }
            }
            if (state.ghost && x === 2 && y === 6)
                addToken(el, 'enemy-poltergeist.png', 'Poltergeist', 'ghost');
            if (paladin)
                addToken(el, 'paladin.png', 'Paladin', 'hero');
            board.append(el);
        }
}
function addToken(el, file, name, cls) {
    const token = document.createElement('span');
    token.className = 'token ' + cls;
    token.textContent = name[0];
    const image = document.createElement('img');
    image.alt = name;
    image.src = art + file;
    image.onload = () => token.replaceChildren(image);
    el.append(token);
}
function render() {
    drawBoard();
    const [title, hint] = phases[state.phase];
    $('phase').textContent = title;
    $('hint').textContent = hint;
    const stats = $('stats');
    stats.replaceChildren();
    for (const [k, label] of [['cubes', 'Hero cubes'], ['strength', 'Strength'], ['grit', 'Grit'], ['light', 'Light'], ['fury', 'Fury'], ['health', 'Health']]) {
        const el = document.createElement('div');
        const value = document.createElement('b');
        value.textContent = String(state[k]);
        const caption = document.createElement('span');
        caption.textContent = label;
        el.append(value, caption);
        stats.append(el);
    }
    const actions = $('actions');
    actions.replaceChildren();
    const captions = { crusade: 'Crusade west · C7', prepare: 'Prepare  +1 Strength', attack: 'Resolve attack' };
    for (const a of state.actions) {
        const title = a.type === 'orient' ? 'Orient ' + a.value + '°' : captions[a.type];
        actions.append(button(title, () => submit(a), a.type === 'prepare' ? 'secondary' : 'primary'));
    }
    if (state.truncated)
        actions.append(button('Replay encounter', () => submit(null), 'primary'));
    $('events').replaceChildren(...state.events.map(e => {
        const li = document.createElement('li');
        li.textContent = e.text;
        return li;
    }));
}
async function refresh() {
    const response = await fetch('/api/table');
    if (!response.ok)
        throw Error('Table unavailable');
    state = await response.json();
    render();
}
async function submit(action) {
    if (busy || !state)
        return;
    busy = true;
    try {
        const response = await fetch(action ? '/api/action' : '/api/reset', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action, revision: state.revision })
        });
        if (!response.ok) {
            await refresh();
            throw Error('The table changed. Review the current decision.');
        }
        state = await response.json();
        $('status').textContent = '';
        render();
    }
    catch (e) {
        $('status').textContent = e instanceof Error ? e.message : 'Table unavailable';
    }
    finally {
        busy = false;
    }
}
for (const [id, labels] of [['coords', [...columns]], ['rows', [...'1234567']]]) {
    for (const label of labels) {
        const span = document.createElement('span');
        span.textContent = label;
        $(id).append(span);
    }
}
for (const id of ['tableTab', 'guideTab'])
    $(id).onclick = () => {
        const guide = id === 'guideTab';
        $('guide').hidden = !guide;
        $('play').hidden = guide;
        $('journal').hidden = guide;
        $('tableTab').setAttribute('aria-pressed', String(!guide));
        $('guideTab').setAttribute('aria-pressed', String(guide));
    };
const portrait = document.querySelector('.portrait');
portrait.onerror = () => { portrait.hidden = true; };
if (portrait.complete && !portrait.naturalWidth)
    portrait.hidden = true;
$('restart').onclick = () => $('dialog').showModal();
$('cancel').onclick = () => $('dialog').close();
$('confirm').onclick = () => { $('dialog').close(); submit(null); };
refresh().catch(() => { $('phase').textContent = 'Table unavailable'; $('hint').textContent = 'Restart the local Python server and refresh this page.'; });
