const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const icon = id => `<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const file = (car,n=0,sm=false) => `assets/${car.id}${n}${sm?'-sm':''}.webp`;
const external = (label,url) => `<a class="text-link" href="${url}" target="_blank" rel="noopener">${label}</a>`;
const num = n => String(n).padStart(2,'0');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const closeButton = '<button class="round close" aria-label="Close">'+icon('close')+'</button>';
const root = $('#overview'), rail = $('#lineup'), viewer = $('#viewer'), comparison = $('#compare');
let elapsed = 0, playing = !motion.matches;
let index = 5, activePhoto = 0, filter = -1, photoSet = [], lightIndex = 0;
const gallery = cars.flatMap((c,i)=>c.photos.map((caption,n)=>({c,i,n,caption})));
rail.innerHTML = cars.map((c,i)=>`<button data-car="${i}" aria-label="${c.year} ${c.name}"><img src="${file(c,0,true)}" alt=""><span><small>${c.year}</small>${c.short}</span></button>`).join('');
function stats(c){
 const values = [['Power',c.ps,'PS'],['0–100 km/h',c.time,'s'],['Top speed',c.speed,'km/h']];
 $('#stats').innerHTML = `<span class="sr">${c.year} ${c.name}</span>` + values.map(([title,val,unit])=>`<div><strong><span>${val}</span> <small>${unit}</small></strong><span class="meta">${title}</span></div>`).join('');
}
function select(i,scroll=true){
 elapsed=0;
 index=(i+cars.length)%cars.length;
 const c=cars[index];
 const first = [1,0,0,3,2,2][index];
 $$('#lineup button').forEach((el,j)=>el.setAttribute('aria-pressed',j===index));
 const card=rail.children[index];
 if(rail.scrollWidth>rail.clientWidth) rail.scrollTo({left:card.offsetLeft-rail.clientWidth/2+card.offsetWidth/2,behavior:scroll&&!motion.matches?'smooth':'instant'});
 const old = $('.scene.visible');
 if(!old.classList.contains(c.id)){
   const scene=document.createElement('div');
   scene.className='scene '+c.id;
   scene.innerHTML=`<img alt="${c.photos[0]}" src="${file(c)}">`;
   $('#scenes').append(scene);
   old.classList.remove('visible');
   old.setAttribute('aria-hidden','true');
   if(!motion.matches) {
    const wipe=document.createElement('div');
    wipe.className='wipe';
    $('#scenes').append(wipe);
    setTimeout(()=>wipe.remove(),950);
   }
   scene.classList.add('visible');
   setTimeout(()=>old.remove(),900);
 }
 $('#explore').textContent='Explore '+c.short;
 stats(c);
 paint(0);
 $('#model-name').textContent=c.name;
 $('.counter').textContent=num(index+1)+' / 06';
 const details=[['Engine',c.engine],['Displacement',c.cc.toLocaleString('en-US')+' cc'],['Power',c.ps+' PS'],['Torque',c.nm.toLocaleString('en-US')+' Nm'],['0–100 km/h',c.time+' s'],['Top speed',c.speed+' km/h'],['Transmission',c.gear],['Drive','Rear-wheel']];
 $('#profile').innerHTML=`<div class="album"><button id="feature" aria-label="Open selected photo"><img loading="lazy" src="${file(c,first)}" alt="${c.photos[first]}"><span class="round">${icon('expand')}</span></button>
 <div class="thumbs">${c.photos.map((p,n)=>`<button aria-label="${p}" aria-pressed="${n===first}" data-photo="${n}"><img loading="lazy" src="${file(c,n,true)}" alt=""></button>`).join('')}</div></div>
 <article><div class="meta">${c.year} &nbsp; / &nbsp; ${c.code} &nbsp; / &nbsp; Black Series</div>
 <h3>${c.headline}</h3><p>${c.story}</p><p>${c.detail}</p></article>
 <dl>${details.map(([k,v])=>`<div><dt class="meta">${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
 <div class="profile-foot">${external('Technical source',c.source)}<div class="controls">${c.id==='gt'?'<a class="outline" href="#drift">Track films</a>':''}<button class="outline compare">${icon('versus')}Compare</button></div></div>`;
 activePhoto=first;
}
const playback=$('#playback'), needle=$('#needle'), rpm=$('#rpm'), ringProgress=$('#progress');
const duration=10500;
let last=0,frame=0;
// Simulate a brief ignition cut at the top of the dial, then recover.
const gaugePeaks=[6200,7000,5600,7000,7900,7100];
function limiter(ms){
 const cycle=ms/380 + .075*Math.sin(ms/317);
 const phase=cycle%1;
 const depth=.046+.012*Math.sin(ms/460);
 const cut=phase<.18 ? phase/.18 : Math.max(0,(.90-phase)/.72);
 return 1-depth*cut*cut*(3-2*cut);
}
function paint(t){
 const rev=limiter(t*duration);
 const speed=Math.round(limiter(Math.floor(t*duration/60)*60)*gaugePeaks[index]/10)*10;
 const label=speed.toLocaleString('en-US');
 if(rpm.textContent!==label)rpm.textContent=label;
 needle.style.clipPath='inset(0 '+((1-rev)*100)+'% 0 0)';
 ringProgress.style.strokeDashoffset=100*(1-t);
}
function tick(now){
 if(!playing)return;
 if(last)elapsed+=Math.min(120,now-last);
 last=now;
 if(elapsed>=duration)select(index+1);
 paint(elapsed/duration);
 frame=requestAnimationFrame(tick);
}
function syncPlayback(){
 cancelAnimationFrame(frame);
 last=0;
 const active=playing && !document.hidden && window.scrollY<root.offsetHeight*.24 &&
   !$('dialog[open]') && !$('header.menu') && !$('.cta').matches(':hover,:focus-visible');
 root.classList.toggle('running',active);
 if(active)frame=requestAnimationFrame(tick);
}
function setPlayback(flag){
 playing=flag;
 playback.title=flag?'Pause showcase':'Play showcase';
 playback.setAttribute('aria-label',playback.title);
 $('#state').setAttribute('d',flag?'M18 16h4v16h-4zM26 16h4v16h-4z':'M19 15l14 9-14 9z');
 $('#stats').setAttribute('aria-live',flag?'off':'polite');
 syncPlayback();
}
select(index,false);
setPlayback(playing);
playback.onclick=()=>setPlayback(!playing);
motion.addEventListener('change',()=>setPlayback(!motion.matches));
for(const evt of ['pointerenter','pointerleave','focus','blur'])$('.cta').addEventListener(evt,syncPlayback);
document.addEventListener('visibilitychange',syncPlayback);
document.addEventListener('close',syncPlayback,true);
document.addEventListener('click',syncPlayback);
addEventListener('scroll',syncPlayback,{passive:true});
for(const c of cars) { const next=new Image();next.fetchPriority='low';next.src=file(c); }
function showModel(i){
 select(i);
 if(location.hash==='#models') $('#models').scrollIntoView();
 else location.hash='models';
}
$('#events').innerHTML=[...cars,{year:2026,name:'The next Black Series',moment:'On 24 March 2026, Mercedes-AMG announced a new Black Series alongside its next GT3. Both grew out of the Concept AMG GT Track Sport. The road car will serve as the homologation model for the racer.'}].map((c,i)=>`<details><summary><b>${c.year}</b><span>${c.name}</span><span class="meta">${c.code||'Announced'}</span>${icon('plus')}</summary>
<div class="history-body"><p>${c.moment}</p>${i<6?`<button class="text-link" data-jump="${i}">Explore ${c.short}</button>`:external('Read the announcement',future)}${i===5?external('Official lap times',ring):''}</div></details>`).join('');
$('#filters').innerHTML = ['All',...cars.map(c=>c.short)].map((a,i)=>`<button data-filter="${i-1}">${a}</button>`).join('');
function renderGallery(f){
 filter=f;
 const list=gallery.filter(p=>filter<0||p.i===filter);
 $$('#filters button').forEach((btn,i)=>btn.setAttribute('aria-pressed',filter===i-1));
 $('#total').textContent=list.length+' photographs';
 $('#photos').innerHTML=list.map(({c,n,caption},i)=>`<button class="photo" data-open="${i}" aria-label="View ${c.short} — ${caption}"><img loading="lazy" src="${file(c,n,true)}" alt="${caption}"><span>${c.short} ${icon('expand')}</span></button>`).join('');
}
renderGallery(-1);
function openPhoto(set,n){
 photoSet=set;
 viewer.innerHTML=closeButton+`<button class="round back" data-slide="-1" aria-label="Previous photo">${icon('prev')}</button>
 <figure><img alt=""><figcaption></figcaption></figure>
 <button class="round forward" data-slide="1" aria-label="Next photo">${icon('next')}</button>`;
 slide(n);
 viewer.showModal();
}
function slide(n){
 lightIndex=(n+photoSet.length)%photoSet.length;
 const {c,n:pos,caption}=photoSet[lightIndex];
 const img=$('#viewer img');
 img.src=file(c,pos);
 img.alt=caption;
 $('#viewer figcaption').innerHTML=`<strong>${c.year} &nbsp; / &nbsp; ${c.name}</strong><span>${caption}</span><span class="meta">${num(lightIndex+1)} / ${num(photoSet.length)}</span>`;
}
function compare(){
 const options=selected=>cars.map((c,i)=>`<option value="${i}" ${selected===i?'selected':''}>${c.short}</option>`).join('');
 comparison.innerHTML=closeButton+`<p class="eyebrow">Black Series</p><h2 id="comp-title">Compare</h2>
 <div class="pickers">${[index,index===0?1:index-1].map((i,j)=>`<div><img alt=""><label><select aria-label="${j?'Second':'First'} car">${options(i)}</select>${icon('next')}</label></div>`).join('')}</div><div id="metrics"></div>`;
 const pickers=$$('.pickers select');
 function update(changed){
  const pair=pickers.map(el=>cars[+el.value]);
  if(pair[0]===pair[1]){
   const other=pickers[1-pickers.indexOf(changed)];
   other.value=other.dataset.before=changed.dataset.before;
   pair[pickers.indexOf(other)]=cars[+other.value];
  }
  pickers.forEach((el,i)=>{el.dataset.before=el.value;el.closest('div').querySelector('img').src=file(pair[i],0,true)});
  const rows=[['Debut','year'],['Engine','engine'],['Capacity','cc','cc'],['Power','ps','PS'],['Torque','nm','Nm'],['0–100 km/h','time','s'],['Top speed','speed','km/h'],['Gearbox','gear']];
  $('#metrics').innerHTML=rows.map(([name,key,u])=>{
   const val=c=>c[key]+(u?' '+u:'');
   return `<div><b>${val(pair[0])}</b><span>${name}</span><b>${val(pair[1])}</b></div>`;
  }).join('');
 }
 pickers.forEach(el=>el.onchange=()=>update(el));
 update();comparison.showModal();
}
$('#credits').innerHTML=closeButton+'<h2>Sources</h2><p>Years refer to the first reveal. Figures use European specifications and metric horsepower (PS). Acceleration is measured from rest. Some top speeds are electronically limited.</p>'+sources.map(a=>external(...a)).join('')+'<h3>Films &amp; photography</h3><p>Mercedes-Benz and Mercedes-AMG photography, including period press images collected from the galleries below. Images and trademarks belong to their respective owners. This independent archive is unaffiliated with Mercedes-Benz.</p>'+external('Mercedes-Benz Media · Lausitzring and Nürburgring footage',launch)+pictures.map(a=>external(...a)).join('')+'<p>Barlow and Barlow Condensed by Jeremy Tribby, SIL Open Font License.</p>';
function menu(open){
 $('header').classList.toggle('menu',open);
 $('#hamburger').setAttribute('aria-expanded',open);
 $('#hamburger').innerHTML=icon(open?'close':'menu');
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button,a,dialog');
 if(!b)return;
 const d=b.dataset;
 if(b.id==='hamburger')return menu(!$('header').classList.contains('menu'));
 if($('header').classList.contains('menu'))menu(false);
 if(b.classList.contains('close'))b.closest('dialog').close();
 if(b.tagName==='DIALOG'&&e.target===b){
  const r=b.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)b.close();
 }
 if(b.classList.contains('compare')) compare();
 if(b.id==='references')$('#credits').showModal();
 if('step' in d)select(index+Number(d.step));
 if('car' in d)select(+d.car);
 if('jump' in d)showModel(+d.jump);
 if('photo' in d){
  activePhoto=+d.photo;
  $$('.thumbs button').forEach(el=>el.setAttribute('aria-pressed',b===el));
  $('#feature img').src=file(cars[index],activePhoto);
  $('#feature img').alt=cars[index].photos[activePhoto];
 }
 if(b.id==='feature')openPhoto(gallery.filter(p=>p.i===index),activePhoto);
 if('filter' in d)renderGallery(+d.filter);
 if('open' in d)openPhoto(gallery.filter(p=>filter===-1||p.i===filter),+d.open);
 if('slide' in d)slide(lightIndex+Number(d.slide));
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')menu(false);
 const dir=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
 if(!dir||e.altKey||e.metaKey||e.ctrlKey)return;
 if(viewer.open)slide(lightIndex+dir);
 else if(!$('dialog[open]')&&window.scrollY<root.offsetHeight*.65){
  e.preventDefault();select(index+dir);
  if(rail.contains(document.activeElement))rail.children[index].focus({preventScroll:true});
 }
});
function swipe(el,callback){
 let x,y;
 el.addEventListener('touchstart',e=>{x=e.touches[0].clientX;y=e.touches[0].clientY},{passive:true});
 el.addEventListener('touchend',e=>{let dx=e.changedTouches[0].clientX-x;
 if(Math.abs(dx)>55&&Math.abs(dx)>Math.abs(e.changedTouches[0].clientY-y)*1.5)callback(dx<0?1:-1)},{passive:true});
}
swipe($('.main-stage'),dir=>select(index+dir));swipe(viewer,dir=>slide(lightIndex+dir));
const sections=$$('main>section');
function mark(){
 $('header').classList.toggle('solid',scrollY>25);
 const id=sections.filter(s=>s.getBoundingClientRect().top<=innerHeight*.34).pop()?.id||'overview';
 $$('#nav a').forEach(a=>a.hash==='#'+id?a.setAttribute('aria-current','location'):a.removeAttribute('aria-current'));
}
mark();addEventListener('scroll',mark,{passive:true});
const reveal=new IntersectionObserver(entries=>entries.forEach(({target,isIntersecting})=>{if(isIntersecting){target.classList.add('in');reveal.unobserve(target)}}),{threshold:.05});
$$('.section-head,.origin,#events details,#timeline h2').forEach(el=>{el.classList.add('reveal');reveal.observe(el)});

// Short, silent excerpts from the 2020 Mercedes-Benz Media press films.
const films=[
 ['gt','Lausitzring','GT Black Series sweeping through a corner at the Lausitzring'],
 ['gt3','GT3','GT Black Series and a Mercedes-AMG GT3 taking a bend together'],
 ['ring','Nordschleife','GT Black Series on the tree-lined Nürburgring Nordschleife']
];
const film=$('#film'),control=$('#film-control'),save=$('#save-clip');
let onScreen=false,playFilms=!motion.matches;
function updateFilmButton(){
 const paused=film.paused;
 control.title=paused?'Play clip':'Pause clip';
 control.setAttribute('aria-label',control.title);
 control.innerHTML='<svg viewBox="0 0 24 24" style="fill:currentColor;stroke:none"><path d="'+(paused?'M6 3v18l15-9z':'M6 4h4v16H6zM14 4h4v16h-4z')+'"/></svg>';
}
function screenFilm(){
 if(playFilms&&onScreen&&!document.hidden&&!$('dialog[open]'))film.play().catch(updateFilmButton);
 else film.pause();
}
film.onplaying=film.onpause=updateFilmButton;
control.onclick=film.onclick=()=>{playFilms=film.paused;screenFilm()};
$$('#reels button').forEach((button,i)=>button.onclick=()=>{
 const [key,name,caption]=films[i];
 $$('#reels button').forEach(b=>b.setAttribute('aria-pressed',button===b));
 film.poster='film/'+key+'.jpg';
 film.src='film/'+key+'.mp4';
 film.setAttribute('aria-label',caption);
 save.href='film/'+key+'.gif';save.download='AMG-GT-'+name+'.gif';
 playFilms=true;screenFilm();
});
new IntersectionObserver(entries=>{
 onScreen=entries[0].intersectionRatio>=.2;screenFilm();
},{threshold:[0,.2]}).observe(film);
document.addEventListener('visibilitychange',screenFilm);
document.addEventListener('close',screenFilm,true);
document.addEventListener('click',e=>{if(e.target.closest('.compare'))screenFilm()});
motion.addEventListener('change',()=>{playFilms=!motion.matches;screenFilm()});
updateFilmButton();
