type RuleEntry = {group:string;name:string;instruction:string;cost:string};
type PracticeAction = {type:string;value:string;next:number;events:string[]};
type PracticeNode = {phase:string;stats:Record<string,number>;figures:Record<string,string>;
  markers:Record<string,Record<string,number>>;walls:[string,string][];hand:string[];actions:PracticeAction[]};
type Practice = {title:string;brief:string;states:PracticeNode[];rooms:Record<string,{face:string;lit:boolean;walls:string;art:string;art_rotation:number}>;
  reference:RuleEntry[]};
const practices:Record<string,Practice & {victory:Practice}> = JSON.parse($('faction-data').textContent!);
const factionNames=Object.keys(practices);
let activeFaction=factionNames[0];
let victoryMode=false;
function logId(){return activeFaction+(victoryMode?'_victory':'');}
type DecisionLog = {node:number;events:string[]};
const practiceLogs:Record<string,DecisionLog[]>=Object.fromEntries(factionNames.flatMap(id=>[[id,[]],[id+'_victory',[]]]));
const select=(id:string)=>$(id) as HTMLSelectElement;
const cells=[...'1234567'].flatMap(y=>[...columns].map(x=>x+y));
const nameOf=(s:string)=>s.charAt(0).toUpperCase()+s.slice(1);
const descriptions:Record<string,string>={
  choose:'Choose an action',activate:'Activate Casty',terror:'Gain Terror',walls:'Place walls',
  wraith:'Move the Wraith',shrine:'Use the Shrine',done:'Position complete',won:'Victory',attack:'Attack figures',ranged:'Shooty?s activation',escape:'Leave the Manor',ritual:'Perform a ritual',dominate:'Dominate a piece'
};
const practiceArt:Record<string,string>={'Entrance':'tile-entrance.png','Armory':'tile-armory-dark.png','Dark':'tile-dark.png','Pit':'tile-starting-pit.png','Poltergeist':'tile-poltergeist.png'};
const tokenArt:Record<string,string>={Spiderling:'spider',Shooty:'skeletons',Paladin:'paladin',Casty:'skeletons','Giant Spider':'spider',
  Wraith:'manor',Warlock:'warlock','Poltergeist':'enemy-poltergeist'};
let inspected='';
function currentPractice() {return victoryMode?practices[activeFaction].victory:practices[activeFaction];}
function currentNode() {
  const last=practiceLogs[logId()].at(-1);
  return currentPractice().states[last?.node ?? 0];
}
function resetFactions() {practiceLogs[logId()]=[];inspected='';renderPractice();}
function cellDescription(space:string) {
  const n=currentNode(),room=currentPractice().rooms[space];
  const pieces=Object.keys(n.figures).filter(u=>n.figures[u]===space);
  const markers=Object.entries(n.markers[space] || {}).map(([m,count])=>m+' ×'+count);
  const walls=n.walls.filter(edge=>edge.includes(space)).map(edge=>'Force wall '+edge.join('–'));
  return [space,room?.face || 'Crypt',room?.walls?'Printed wall '+room.walls:'',...pieces,...markers,...walls].filter(Boolean).join(' · ');
}
function availableChoices() {
  return currentNode().actions.filter(a=>a.type===select('fAction').value);
}
function fillChoices() {
  const choices=availableChoices();
  select('fChoice').replaceChildren(...choices.map(a=>new Option(a.value || a.type,a.value)));
  const needsTarget=choices.length>1 && choices.some(a=>a.value);
  if(needsTarget){select('fChoice').prepend(new Option('Choose?',''));select('fChoice').value='';}
  ($('fCommit') as HTMLButtonElement).disabled=needsTarget;
  $('choiceLabel').hidden=!choices.some(a=>a.value);
  drawPracticeBoard();
}
function drawPracticeBoard() {
  const n=currentNode(),rooms=currentPractice().rooms;
  const choices=availableChoices();
  const board=cells.map(space=>{
    const onBoard=choices.some(a=>a.value===space);
    const b=button('',()=>{
      inspected=space;
      if(onBoard){select('fChoice').value=space;($('fCommit') as HTMLButtonElement).disabled=false;}
      drawPracticeBoard();
    },'cell'+(onBoard?' available':''));
    b.title=cellDescription(space);b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',String(inspected===space));
    const room=rooms[space];
    if(room) {
      const face=document.createElement('span');
      face.className='face '+(room.lit?'lit':'dark');
      const file=room.art ?? practiceArt[room.face];
      face.textContent=room.face;
      if(file){
        const illustration=document.createElement('span');
        illustration.className='room-art'; illustration.style.backgroundImage='url('+art+file+')';
        illustration.style.transform='rotate('+room.art_rotation+'deg)'; face.append(illustration);
      }

      for(const [a,z] of n.walls)if(a===space||z===space) {
        const other=a===space?z:a;
        const d=other[1]>space[1]?'S':other[1]<space[1]?'N':other[0]>space[0]?'E':'W';
        face.classList.add('wall'+d);
      }
      b.append(face);
    }
    const figures=Object.entries(n.figures).filter(([,p])=>p===space);
    if(figures.length) {
      const [u]=figures[0],file=tokenArt[u] || 'enemy-poltergeist';
      addToken(b,file+'.png',u,'hero');
    }
    const count=Object.values(n.markers[space] || {}).reduce((x,y)=>x+y,0);
    if(count || figures.length>1){const tag=document.createElement('small');tag.className='counter';tag.textContent=String(count+figures.length);b.append(tag);}
    return b;
  });
  $('fBoard').replaceChildren(...board);
  $('spaceContents').textContent=inspected?cellDescription(inspected):'Select a space to inspect its room, figures, and markers.';
}
// Rectangles are percentages of the full, uncropped faction PDF page.
type PrintedSlot = [string,number,number,number,number];
const printedSlots:Record<string,PrintedSlot[]> = {
  paladin:[['Prepare',5,26,28,6],['Sprint',5,35,28,7],['Crusade',5,46,28,7]],
  skeletons:[['Ranged Strike',1,36,23,21],['Arm',25,36,15,21],['Breach',41,36,17,21],['Loot',79,36,20,21]],
  spider:[['Feed',8,25,45,5],['Scare',8,30,45,6],['Move',4,41,55,9]],
  manor:[['Place force wall',34,36,44,9],['Move Wraith',34,44,44,9],['Perform ritual',28,56,56,7]],
  warlock:[['Syphon',4,57,30,8],['Sneak',38,57,30,8],['Summon Poltergeist',4,72,30,8],['Conjure Treasure',38,72,30,8],['Dominate',61,14,16,15]]
};
function boardUrl(role:string){return art+'player-board-'+role+'.jpg';}
function renderPlayerBoard(types:string[]){
  const sheet=$('playerSheet') as HTMLImageElement;
  $('boardEdition').textContent=activeFaction==='manor'?'Retail objective: 14 Seals. The kit board shows an earlier target.':activeFaction==='warlock'?'Retail Warlock rule: once you place a dominated figure or treasure in the 6+ slot, Skittish removes only 1 Curse from your board.':'';
  sheet.alt=nameOf(activeFaction)+' printed player board';sheet.src=boardUrl(activeFaction);
  $('printedChoices').replaceChildren(...printedSlots[activeFaction].filter(([name])=>types.includes(name)).map(([name,x,y,w,h])=>{
    const b=button('',()=>{select('fAction').value=name;fillChoices();(select('fChoice').parentElement!.hidden?$('fCommit'):select('fChoice')).focus();},'printedSlot');
    b.title=name;b.setAttribute('aria-label',name);Object.assign(b.style,{left:x+'%',top:y+'%',width:w+'%',height:h+'%'});return b;
  }));
}
$('boardZoom').onclick=()=>{
  select('formSheet').value='spider';$('formPreview').hidden=activeFaction!=='spider';
  ($('enlargedSheet') as HTMLImageElement).src=boardUrl(activeFaction);
  ($('sheetDialog') as HTMLDialogElement).showModal();
};
select('formSheet').onchange=()=>{($('enlargedSheet') as HTMLImageElement).src=boardUrl(select('formSheet').value);};
$('closeSheet').onclick=()=>($('sheetDialog') as HTMLDialogElement).close();
function renderPractice() {
  const p=currentPractice(),n=currentNode(),history=practiceLogs[logId()];
  $('positionTitle').textContent=p.title;
  $('fRole').textContent=nameOf(activeFaction);
  const img=$('fPortrait') as HTMLImageElement;img.hidden=false;img.onerror=()=>{img.hidden=true;};img.src=art+activeFaction+'.png';
  $('rolePicker').replaceChildren(...factionNames.map(id=>{
    const b=button(nameOf(id),()=>{activeFaction=id;inspected='';renderPractice();renderReference();});
    b.setAttribute('aria-pressed',String(id===activeFaction));return b;
  }));
  $('fStats').replaceChildren(...Object.entries(n.stats).map(([k,v])=>{
    const el=document.createElement('div'),b=document.createElement('b'),label=document.createElement('span');
    b.textContent=String(v);label.textContent=k;el.append(b,label);return el;
  }));
  $('fPhase').textContent=descriptions[n.phase] || nameOf(n.phase);
  $('fRule').textContent=n.phase==='won'?nameOf(activeFaction)+' meets the retail victory condition.':n.phase==='done'?'This practice decision is resolved. Replay it or choose another faction.':p.brief;
  $('fHand').textContent=n.hand.length?'Your hand · '+n.hand.join(', '):'';
  const types=[...new Set(n.actions.map(a=>a.type))];
  select('fAction').replaceChildren(...types.map(t=>new Option(t,t)));
  renderPlayerBoard(types);
  $('actionLabel').hidden=!types.length;
  $('fCommit').textContent=types.length?'Apply action':'Replay position';
  ($('fUndo') as HTMLButtonElement).disabled=!history.length;
  const events=[p.title+' begins.',...history.flatMap(h=>h.events)];
  $('fEvents').replaceChildren(...events.map(s=>{const li=document.createElement('li');li.textContent=s;return li;}));
  $('fStatus').textContent=history.at(-1)?.events.at(-1) || '';
  fillChoices();
}
function renderReference() {
  $('fReference').replaceChildren(...practices[activeFaction].reference.map(rule=>{
    const d=document.createElement('details'),s=document.createElement('summary'),p=document.createElement('p');
    s.textContent=rule.name+' · '+rule.group;p.textContent=rule.cost+'. '+rule.instruction;d.append(s,p);return d;
  }));
}
select('fMode').onchange=()=>{victoryMode=select('fMode').value==='victory';inspected='';renderPractice();};
select('fAction').onchange=fillChoices;
select('fChoice').onchange=()=>{const choice=select('fChoice').value;($('fCommit') as HTMLButtonElement).disabled=!choice;if(cells.includes(choice)){inspected=choice;drawPracticeBoard();}};
$('fCommit').onclick=()=>{
  if(!currentNode().actions.length){resetFactions();return;}
  const a=availableChoices().find(candidate=>candidate.value===select('fChoice').value);
  if(!a)return;
  practiceLogs[logId()].push({node:a.next,events:a.events});renderPractice();
};
$('fUndo').onclick=()=>{practiceLogs[logId()].pop();renderPractice();};
for(const [id,labels] of [['fCols',[...columns]],['fRows',[...'1234567']]] as const) {
  $(id).replaceChildren(...labels.map(s=>{const el=document.createElement('span');el.textContent=s;return el;}));
}
renderPractice();renderReference();
