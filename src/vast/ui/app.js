"use strict";
const $ = (id) => document.getElementById(id);
const encounter = document.getElementById('offline-encounter');
const offline = encounter ? JSON.parse(encounter.textContent) : null;
const art = offline ? './assets/private/' : '/assets/private/';
let nodeIndex = 0;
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
                const file = t.art ?? faces[name];
                const face = document.createElement('div');
                face.className = 'face ' + (t.lit ? 'lit' : 'dark');
                if (file)
                    face.style.backgroundImage = 'url(' + art + file + ')';
                face.style.transform = 'rotate(' + (t.art_rotation ?? t.rotation) + 'deg)';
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
    if (offline) {
        state = offline[nodeIndex].observation;
        render();
        return;
    }
    const response = await fetch('/api/table');
    if (!response.ok)
        throw Error('Table unavailable');
    state = await response.json();
    render();
}
async function submit(action) {
    if (busy || !state)
        return;
    if (offline) {
        nodeIndex = action ? offline[nodeIndex].next[state.actions.indexOf(action)] : 0;
        await refresh();
        return;
    }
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
for (const id of ['factionTab', 'tableTab', 'guideTab'])
    $(id).onclick = () => {
        const factions = id === 'factionTab';
        const guide = id === 'guideTab';
        $('factions').hidden = !factions;
        $('encTitle').hidden = factions;
        $('guide').hidden = !guide;
        $('play').hidden = factions || guide;
        $('journal').hidden = factions || guide;
        for (const tab of ['factionTab', 'tableTab', 'guideTab'])
            $(tab).setAttribute('aria-pressed', String(tab === id));
    };
const portrait = document.querySelector('#play .portrait');
portrait.onerror = () => { portrait.hidden = true; };
if (portrait.complete && !portrait.naturalWidth)
    portrait.hidden = true;
$('restart').onclick = () => {
    const factions = !$('factions').hidden;
    $('dialog').querySelector('h2').textContent = factions ? 'Restart this practice position?' : 'Restart this encounter?';
    $('dialog').querySelector('p').textContent = factions ? 'Return this faction to its opening practice position.' : 'Return the Paladin to the Entrance.';
    $('confirm').textContent = factions ? 'Restart position' : 'Restart encounter';
    $('dialog').showModal();
};
$('cancel').onclick = () => $('dialog').close();
$('confirm').onclick = () => { $('dialog').close(); if (!$('factions').hidden)
    resetFactions();
else
    submit(null); };
refresh().catch(() => { $('phase').textContent = 'Table unavailable'; $('hint').textContent = 'Restart the local Python server and refresh this page.'; });
const practices = JSON.parse($('faction-data').textContent);
const factionNames = Object.keys(practices);
let activeFaction = factionNames[0];
let victoryMode = false;
function logId() { return activeFaction + (victoryMode ? '_victory' : ''); }
const practiceLogs = Object.fromEntries(factionNames.flatMap(id => [[id, []], [id + '_victory', []]]));
const select = (id) => $(id);
const cells = [...'1234567'].flatMap(y => [...columns].map(x => x + y));
const nameOf = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const descriptions = {
    choose: 'Choose an action', activate: 'Activate Casty', terror: 'Gain Terror', walls: 'Place walls',
    wraith: 'Move the Wraith', shrine: 'Use the Shrine', done: 'Position complete', won: 'Victory', attack: 'Attack figures', ranged: 'Shooty?s activation', escape: 'Leave the Manor', ritual: 'Perform a ritual', dominate: 'Dominate a piece'
};
const practiceArt = { 'Entrance': 'tile-entrance.png', 'Armory': 'tile-armory-dark.png', 'Dark': 'tile-dark.png', 'Pit': 'tile-starting-pit.png', 'Poltergeist': 'tile-poltergeist.png' };
const tokenArt = { Spiderling: 'spider', Shooty: 'skeletons', Paladin: 'paladin', Casty: 'skeletons', 'Giant Spider': 'spider',
    Wraith: 'manor', Warlock: 'warlock', 'Poltergeist': 'enemy-poltergeist' };
let inspected = '';
function currentPractice() { return victoryMode ? practices[activeFaction].victory : practices[activeFaction]; }
function currentNode() {
    const last = practiceLogs[logId()].at(-1);
    return currentPractice().states[last?.node ?? 0];
}
function resetFactions() { practiceLogs[logId()] = []; inspected = ''; renderPractice(); }
function cellDescription(space) {
    const n = currentNode(), room = currentPractice().rooms[space];
    const pieces = Object.keys(n.figures).filter(u => n.figures[u] === space);
    const markers = Object.entries(n.markers[space] || {}).map(([m, count]) => m + ' ×' + count);
    const walls = n.walls.filter(edge => edge.includes(space)).map(edge => 'Force wall ' + edge.join('–'));
    return [space, room?.face || 'Crypt', room?.walls ? 'Printed wall ' + room.walls : '', ...pieces, ...markers, ...walls].filter(Boolean).join(' · ');
}
function availableChoices() {
    return currentNode().actions.filter(a => a.type === select('fAction').value);
}
function fillChoices() {
    const choices = availableChoices();
    select('fChoice').replaceChildren(...choices.map(a => new Option(a.value || a.type, a.value)));
    const needsTarget = choices.length > 1 && choices.some(a => a.value);
    if (needsTarget) {
        select('fChoice').prepend(new Option('Choose?', ''));
        select('fChoice').value = '';
    }
    $('fCommit').disabled = needsTarget;
    $('choiceLabel').hidden = !choices.some(a => a.value);
    drawPracticeBoard();
}
function drawPracticeBoard() {
    const n = currentNode(), rooms = currentPractice().rooms;
    const choices = availableChoices();
    const board = cells.map(space => {
        const onBoard = choices.some(a => a.value === space);
        const b = button('', () => {
            inspected = space;
            if (onBoard) {
                select('fChoice').value = space;
                $('fCommit').disabled = false;
            }
            drawPracticeBoard();
        }, 'cell' + (onBoard ? ' available' : ''));
        b.title = cellDescription(space);
        b.setAttribute('aria-label', b.title);
        b.setAttribute('aria-pressed', String(inspected === space));
        const room = rooms[space];
        if (room) {
            const face = document.createElement('span');
            face.className = 'face ' + (room.lit ? 'lit' : 'dark');
            const file = room.art ?? practiceArt[room.face];
            face.textContent = room.face;
            if (file) {
                const illustration = document.createElement('span');
                illustration.className = 'room-art';
                illustration.style.backgroundImage = 'url(' + art + file + ')';
                illustration.style.transform = 'rotate(' + room.art_rotation + 'deg)';
                face.append(illustration);
            }
            for (const [a, z] of n.walls)
                if (a === space || z === space) {
                    const other = a === space ? z : a;
                    const d = other[1] > space[1] ? 'S' : other[1] < space[1] ? 'N' : other[0] > space[0] ? 'E' : 'W';
                    face.classList.add('wall' + d);
                }
            b.append(face);
        }
        const figures = Object.entries(n.figures).filter(([, p]) => p === space);
        if (figures.length) {
            const [u] = figures[0], file = tokenArt[u] || 'enemy-poltergeist';
            addToken(b, file + '.png', u, 'hero');
        }
        const count = Object.values(n.markers[space] || {}).reduce((x, y) => x + y, 0);
        if (count || figures.length > 1) {
            const tag = document.createElement('small');
            tag.className = 'counter';
            tag.textContent = String(count + figures.length);
            b.append(tag);
        }
        return b;
    });
    $('fBoard').replaceChildren(...board);
    $('spaceContents').textContent = inspected ? cellDescription(inspected) : 'Select a space to inspect its room, figures, and markers.';
}
const printedSlots = {
    paladin: [['Prepare', 5, 26, 28, 6], ['Sprint', 5, 35, 28, 7], ['Crusade', 5, 46, 28, 7]],
    skeletons: [['Ranged Strike', 1, 36, 23, 21], ['Arm', 25, 36, 15, 21], ['Breach', 41, 36, 17, 21], ['Loot', 79, 36, 20, 21]],
    spider: [['Feed', 8, 25, 45, 5], ['Scare', 8, 30, 45, 6], ['Move', 4, 41, 55, 9]],
    manor: [['Place force wall', 34, 36, 44, 9], ['Move Wraith', 34, 44, 44, 9], ['Perform ritual', 28, 56, 56, 7]],
    warlock: [['Syphon', 4, 57, 30, 8], ['Sneak', 38, 57, 30, 8], ['Summon Poltergeist', 4, 72, 30, 8], ['Conjure Treasure', 38, 72, 30, 8], ['Dominate', 61, 14, 16, 15]]
};
function boardUrl(role) { return art + 'player-board-' + role + '.jpg'; }
function renderPlayerBoard(types) {
    const sheet = $('playerSheet');
    $('boardEdition').textContent = activeFaction === 'manor' ? 'Retail objective: 14 Seals. The kit board shows an earlier target.' : activeFaction === 'warlock' ? 'Retail Warlock rule: once you place a dominated figure or treasure in the 6+ slot, Skittish removes only 1 Curse from your board.' : '';
    sheet.alt = nameOf(activeFaction) + ' printed player board';
    sheet.src = boardUrl(activeFaction);
    $('printedChoices').replaceChildren(...printedSlots[activeFaction].filter(([name]) => types.includes(name)).map(([name, x, y, w, h]) => {
        const b = button('', () => { select('fAction').value = name; fillChoices(); (select('fChoice').parentElement.hidden ? $('fCommit') : select('fChoice')).focus(); }, 'printedSlot');
        b.title = name;
        b.setAttribute('aria-label', name);
        Object.assign(b.style, { left: x + '%', top: y + '%', width: w + '%', height: h + '%' });
        return b;
    }));
}
$('boardZoom').onclick = () => {
    select('formSheet').value = 'spider';
    $('formPreview').hidden = activeFaction !== 'spider';
    $('enlargedSheet').src = boardUrl(activeFaction);
    $('sheetDialog').showModal();
};
select('formSheet').onchange = () => { $('enlargedSheet').src = boardUrl(select('formSheet').value); };
$('closeSheet').onclick = () => $('sheetDialog').close();
function renderPractice() {
    const p = currentPractice(), n = currentNode(), history = practiceLogs[logId()];
    $('positionTitle').textContent = p.title;
    $('fRole').textContent = nameOf(activeFaction);
    const img = $('fPortrait');
    img.hidden = false;
    img.onerror = () => { img.hidden = true; };
    img.src = art + activeFaction + '.png';
    $('rolePicker').replaceChildren(...factionNames.map(id => {
        const b = button(nameOf(id), () => { activeFaction = id; inspected = ''; renderPractice(); renderReference(); });
        b.setAttribute('aria-pressed', String(id === activeFaction));
        return b;
    }));
    $('fStats').replaceChildren(...Object.entries(n.stats).map(([k, v]) => {
        const el = document.createElement('div'), b = document.createElement('b'), label = document.createElement('span');
        b.textContent = String(v);
        label.textContent = k;
        el.append(b, label);
        return el;
    }));
    $('fPhase').textContent = descriptions[n.phase] || nameOf(n.phase);
    $('fRule').textContent = n.phase === 'won' ? nameOf(activeFaction) + ' meets the retail victory condition.' : n.phase === 'done' ? 'This practice decision is resolved. Replay it or choose another faction.' : p.brief;
    $('fHand').textContent = n.hand.length ? 'Your hand · ' + n.hand.join(', ') : '';
    const types = [...new Set(n.actions.map(a => a.type))];
    select('fAction').replaceChildren(...types.map(t => new Option(t, t)));
    renderPlayerBoard(types);
    $('actionLabel').hidden = !types.length;
    $('fCommit').textContent = types.length ? 'Apply action' : 'Replay position';
    $('fUndo').disabled = !history.length;
    const events = [p.title + ' begins.', ...history.flatMap(h => h.events)];
    $('fEvents').replaceChildren(...events.map(s => { const li = document.createElement('li'); li.textContent = s; return li; }));
    $('fStatus').textContent = history.at(-1)?.events.at(-1) || '';
    fillChoices();
}
function renderReference() {
    $('fReference').replaceChildren(...practices[activeFaction].reference.map(rule => {
        const d = document.createElement('details'), s = document.createElement('summary'), p = document.createElement('p');
        s.textContent = rule.name + ' · ' + rule.group;
        p.textContent = rule.cost + '. ' + rule.instruction;
        d.append(s, p);
        return d;
    }));
}
select('fMode').onchange = () => { victoryMode = select('fMode').value === 'victory'; inspected = ''; renderPractice(); };
select('fAction').onchange = fillChoices;
select('fChoice').onchange = () => { const choice = select('fChoice').value; $('fCommit').disabled = !choice; if (cells.includes(choice)) {
    inspected = choice;
    drawPracticeBoard();
} };
$('fCommit').onclick = () => {
    if (!currentNode().actions.length) {
        resetFactions();
        return;
    }
    const a = availableChoices().find(candidate => candidate.value === select('fChoice').value);
    if (!a)
        return;
    practiceLogs[logId()].push({ node: a.next, events: a.events });
    renderPractice();
};
$('fUndo').onclick = () => { practiceLogs[logId()].pop(); renderPractice(); };
for (const [id, labels] of [['fCols', [...columns]], ['fRows', [...'1234567']]]) {
    $(id).replaceChildren(...labels.map(s => { const el = document.createElement('span'); el.textContent = s; return el; }));
}
renderPractice();
renderReference();
