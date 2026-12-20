// Dimensions on the circuit are in metres. A closed cubic B-spline keeps the
// tangent and curvature continuous as the camera follows each corner.
const startDrift = (() => {
 const canvas=$('#asphalt'),ctx=canvas.getContext('2d'),map=$('#map').getContext('2d');
 const run=$('#run'),pace=$('#pace'),panel=$('#circuit'),garage=$('#garage');
 const tau=Math.PI*2,clamp=(x,min=0,max=1)=>Math.max(min,Math.min(max,x));
 const mod=(a,n)=>(a%n+n)%n;
 const controls=[[8,15],[54,15],[110,15],[136,36],[108,68],[92,39],[60,39],[54,82],[16,84],[6,58],[11,28]];
 const points=[];
 let length=0;
 for(let i=0;i<controls.length;i++)for(let j=0;j<160;j++){
   const t=j/160,u=1-t;
   const weights=[u*u*u,4-6*t*t+3*t*t*t,4-6*u*u+3*u*u*u,t*t*t];
   const at=k=>weights.reduce((a,w,n)=>a+w*controls[(i+n)%controls.length][k]/6,0);
   const x=at(0),y=at(1),prev=points.at(-1);
   if(prev)length+=Math.hypot(x-prev.x,y-prev.y);
   points.push({x,y,s:length});
 }
 length+=Math.hypot(points[0].x-points.at(-1).x,points[0].y-points.at(-1).y);
 function point(s){
   s=mod(s,length);
   let low=0,high=points.length;
   while(high-low>1){const mid=(low+high)>>1;if(points[mid].s>s)high=mid;else low=mid}
   const a=points[low],b=points[high]||points[0],t=(s-a.s)/((high===points.length?length:b.s)-a.s);
   return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t};
 }
 function angle(s,d=.65){
   const a=point(s-d),b=point(s+d);
   return Math.atan2(b.y-a.y,b.x-a.x);
 }
 function curve(s){
   const k=angle(s+2)-angle(s-2);
   return Math.atan2(Math.sin(k),Math.cos(k))/4;
 }
 function shift(p,a,x,y){
   return {x:p.x+Math.cos(a)*x-Math.sin(a)*y,y:p.y+Math.sin(a)*x+Math.cos(a)*y};
 }
 // Brake before entry, clip the kerb and progressively unwind the rear slip.
 const samplesPerLap=Math.ceil(length*4);
 const offsets=Array.from({length:samplesPerLap},(_,i)=>{
   const s=i*length/samplesPerLap;
   const turn=Math.tanh(curve(s)*26);
   const adjacent=Math.tanh((curve(s+16)+curve(s-16))*16);
   return clamp(4.8*turn-2.7*adjacent,-3.05,3.05);
 });
 // Smooth the racing line and slide angle across changes in corner radius.
 function smooth(data,radius){
   return data.map((_,i)=>{
     let sum=0,weight=0;
     for(let k=-radius;k<=radius;k++){
       const w=1+Math.cos(Math.PI*k/radius);
       sum+=data[mod(i+k,data.length)]*w;weight+=w;
     }
     return sum/weight;
   });
 }
 function interpolate(data,s){
   const pos=mod(s,length)*samplesPerLap/length,i=Math.floor(pos);
   return data[i]+(data[(i+1)%samplesPerLap]-data[i])*(pos-i);
 }
 const line=smooth(offsets,50);
 const sideslip=smooth(offsets.map((_,i)=>{
   const k=curve(i*length/samplesPerLap-1);
   return .383*Math.tanh(k*27)*clamp((Math.abs(k)-.009)*34);
 }),32);
 function carAt(s){
   return shift(point(s),angle(s),0,interpolate(line,s));
 }
 function pose(s){
   const a=carAt(s-2.1),b=carAt(s+2.1),forward=Math.atan2(b.y-a.y,b.x-a.x);
   const slip=interpolate(sideslip,s);
   return {...carAt(s),forward,slip,yaw:forward+slip,steer:-slip+Math.atan(1.35*curve(s))};
 }
 const speeds=smooth(offsets.map((_,i)=>{
   const s=i*length/samplesPerLap;
   const bend=Math.max(...[-4,0,4,9,13].map((d,j)=>Math.abs(curve(s+d))*[.88,1,1,.80,.5][j]));
   return Math.min(24,Math.sqrt(11.7/Math.max(.01,bend)));
 }),32);
 function speed(s){return interpolate(speeds,s)}
 let seed=621;
 function random(){seed=(seed*16807)%2147483647;return seed/2147483647}
 function surface(w,h){
   const c=document.createElement('canvas');c.width=w;c.height=h;
   return c.getContext('2d');
 }
 const scale=24,road=surface(164*scale,122*scale);
 road.scale(scale,scale);road.translate(12,10);
 road.fillStyle='#404d36';road.fillRect(-12,-10,164,122);
 for(let i=-15;i<166;i+=5){
   road.fillStyle='#b4b36913';road.fillRect(i,-10,2.5,122);
 }
 function path(c,pts){
   c.beginPath();for(const p of pts)c.lineTo(p.x,p.y);c.closePath();
 }
 function stroke(c,color,width,dash=[]){
   c.lineWidth=width;c.strokeStyle=color;c.setLineDash(dash);c.stroke();c.setLineDash([]);
 }
 path(road,points);
 stroke(road,'#272929',17.4);
 stroke(road,'#747877',17.1);
 stroke(road,'#c8c8bd',16.95);
 stroke(road,'#6b6d68',16.6);
 stroke(road,'#465439',16.3);
 stroke(road,'#9b8f77',14.1);
 stroke(road,'#313639',13);
 stroke(road,'#923333',12.2);
 stroke(road,'#d8d7cb',12.2,[1.7,1.7]);
 stroke(road,'#4c5051',10.7);
 stroke(road,'#e6e4d7',10.4);
 stroke(road,'#4c5051',10.13);
 for(let i=0;i<length;i+=.24){
   const a=angle(i),p=point(i);
   road.save();road.translate(p.x,p.y);road.rotate(a);road.fillStyle='#161b1f45';
   for(const side of [-1,1])road.fillRect(0,side*5.78-.38,.036,.76);
   road.restore();
 }
 const samples=Array.from({length:Math.floor(length*3)},(_,j)=>pose(j/3));
 for(let i=0;i<46;i++){
   const side=i%2?-.77:.77,off=random()*1.48-.74,phase=random()*tau;
   const pts=samples.map((p,j)=>shift(p,p.yaw,-1.2,side+off+.38*Math.sin(j*.018+phase)));
   path(road,pts);stroke(road,'#14171c10',.2+random()*.18);
 }
 // A lightly granulated asphalt surface, drawn once.
 const texture=road.getImageData(0,0,road.canvas.width,road.canvas.height);
 for(let i=0;i<texture.data.length;i+=4){
   const noise=(random()-.5)*19;
   for(let c=0;c<3;c++)texture.data[i+c]+=noise;
 }
 road.putImageData(texture,0,0);
 const meadowPatch=surface(5*scale,9*scale);
 meadowPatch.drawImage(road.canvas,0,0,5*scale,9*scale,0,0,5*scale,9*scale);
 const flecks=surface(240,240);
 for(let j=0;j<8200;j++){
   flecks.fillStyle=j%2?'#00000021':'#ffffff17';
   flecks.fillRect(random()*240,random()*240,random()*1.3,random()*1.3);
 }
 const grit=ctx.createPattern(flecks.canvas,'repeat');
 // Each silhouette has its own wheelbase, glasshouse, bonnet and aero details.
 const styles=[
   [4.09,1.81,2.43,'#bcc5cd',-.22,.12,0],
   [4.65,1.92,2.72,'#d4d8db',-.19,.22,0],
   [4.59,1.96,2.56,'#999fa6',-.25,.15,1],
   [4.71,1.84,2.76,'#e12428',-.20,.22,2],
   [4.63,1.94,2.68,'#ffbf24',-.29,.10,2],
   [4.60,2.02,2.63,'#b9c1c7',-.26,.10,3]
 ];
 function buildCar(i){
   const [l,w,base,color,back,front,wing]=styles[i],c=surface(924,460);
   c.translate(462,230);c.scale(820,384);
   function paint(d,fill,border,width=.002){
     const shape=new Path2D(d);c.fillStyle=fill;c.fill(shape);
     if(border){c.strokeStyle=border;c.lineWidth=width;c.stroke(shape)}
   }
   function rect(x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
   function grad(x,y,ex,ey,colors){
     const g=c.createLinearGradient(x,y,ex,ey);
     for(const [t,v] of colors)g.addColorStop(t,v);
     return g;
   }
   function pair(f){c.save();f();c.scale(1,-1);f();c.restore()}
   const black='#101318',glass=grad(0,-.4,.09,.41,[[0,'#10161c'],[.3,'#1a2734'],[.43,'#40505d'],[.52,'#242d35'],[1,'#0c1016']]);
   const metallic=grad(0,-.5,0,.5,[[0,'#030a1290'],[.07,'#ffffff7a'],[.14,'#e6f4ff22'],[.26,'#ffffff60'],[.44,'#f5f5fa15'],[.68,'#0a121931'],[.84,'#fff6'],[.91,'#111a2555'],[1,'#0a0d13b0']]);
   const flared=i===2||i===5,waist=flared?.411:.456;
   const outline='M-.50 0 Q-.50 -.37 -.472 -.424 Q-.405 -.51 -.295 -.494 L-.18 -.475 Q.04 -'+waist+' .17 -.472 Q.31 -.514 .416 -.44 Q.504 -.39 .506 0 Q.504 .39 .416 .44 Q.31 .514 .17 .472 Q.04 '+waist+' -.18 .475 L-.295 .494 Q-.405 .51 -.472 .424 Q-.50 .37 -.50 0Z';
   paint('M.34 -.46 Q.53 -.47 .52 0 Q.53 .47 .34 .46Z',black);
   paint(outline,color,'#1b2025',.008);paint(outline,metallic);
   pair(()=>{
     rect(-.22,.453,.397,.022,black);
     paint('M-.465 .41 L-.455 .25 Q-.49 .2 -.495 .11 L-.49 .29Z','#810613');
     paint('M-.455 .39 L-.48 .29 L-.49 .16 L-.484 .3Z','#ff3c30');
     paint('M.366 .411 Q.47 .405 .48 .222 L.429 .26Z',black);
     paint('M.391 .40 Q.467 .37 .471 .248 L.454 .28Z','#e3f8ff');
     paint('M.177 .317 L.419 .249 L.439 .209Z','#0a0c122a');
     paint('M.174 .303 L.416 .245 L.365 .252Z','#fff8');
     paint('M-.34 .453 Q-.23 .37 -.155 .379 L.14 .378 Q.02 .418 -.34 .453Z','#14213160');
     paint('M-.145 .41 L.075 .42 L.12 .481 L.056 .445Z','#141923');
     paint('M.047 .474 Q.078 .595 .099 .527 L.09 .46Z',i===5?black:color,'#23272d');
     if(flared||i===4){
       for(let n=0;n<5;n++)rect(.22+n*.015,.376,.008,.059,black);
     }
     if(i===4||i===2||i===3)for(let n=0;n<4;n++)rect(front+.116+n*.017,.103,.009,.108,'#131a20');
     rect(-.497,.20,.021,.099,'#13161a');
     rect(-.503,.211,.014,.071,'#747e86');
   });
   const cabin='M'+(back-.135)+' 0 Q'+(back-.114)+' -.359 '+back+' -.386 L'+(front-.08)+' -.395 Q'+(front+.075)+' -.342 '+(front+.081)+' 0 Q'+(front+.075)+' .342 '+(front-.08)+' .395 L'+back+' .386 Q'+(back-.114)+' .359 '+(back-.135)+' 0Z';
   paint(cabin,glass,'#111921',.009);
   const roof='M'+back+' -.335 Q'+(front-.124)+' -.367 '+(front-.064)+' -.312 Q'+(front-.015)+' 0 '+(front-.064)+' .312 Q'+(front-.124)+' .367 '+back+' .335 Q'+(back-.036)+' 0 '+back+' -.335Z';
   paint(roof,i===0||i===2||i===5?'#242930':color,'#10151b',.005);
   paint(roof,grad(0,-.35,0,.35,[[0,'#1116'],[.14,'#fff4'],[.5,'#fff1'],[1,'#0003']]));
   if(i===4)pair(()=>rect(back+.014,.111,.30,.004,'#30250b99'));
   if(i===5){
     paint('M.215 -.186 L.371 -.153 L.407 0 L.371 .153 L.215 .186 Q.245 0 .215 -.186Z',black);
     for(let j=0;j<10;j++)rect(.243+j*.012,-.142,.004,.284,'#424852');
   }
   paint('M.471 -.215 Q.523 0 .471 .215 Q.548 0 .471 -.215Z',black);
   if(wing>1){
     pair(()=>rect(-.474,.212,.077,.016,black));
     rect(-.491,-.454,.048,.908,black);
     rect(-.48,-.454,.003,.908,'#fff5');
     pair(()=>rect(-.509,.449,.083,.011,black));
     if(wing===3){rect(-.511,-.438,.013,.876,black);rect(-.504,-.43,.003,.86,'#888f95')}
   }else rect(-.481,-.35,.012,.70,wing?black:'#33393499');
   return c.canvas;
 }
 const models=styles.map((_,i)=>buildCar(i));
 const puff=surface(96,96);
 const cloud=puff.createRadialGradient(48,48,1,48,48,48);
 cloud.addColorStop(0,'#f1f4f7aa');cloud.addColorStop(.5,'#d9dfe45e');cloud.addColorStop(1,'#c7d1dc00');
 puff.fillStyle=cloud;puff.fillRect(0,0,96,96);
 let id=5,overview=false,running=!motion.matches,visible=false,raf=0,previous=0;
 const entry=45;
 let s=entry,elapsedTime=0,lastTrail=-10;
 const trail=[],smoke=[];
 function effects(p,dt){
   if(s-lastTrail>.13){
     const [,w,base]=styles[id];
     const wheels=[-.42,.42].map(side=>shift(p,p.yaw,-base*.50,side*w));
     trail.push({wheels,alpha:clamp((Math.abs(p.slip)-.09)*4)});
     if(trail.length>170)trail.shift();
     lastTrail=s;
     if(Math.abs(p.slip)>.245 && random()<.46){
       for(const pt of wheels)smoke.push({...pt,birth:elapsedTime,size:.33+random()*.23,v:random()-.5});
     }
   }
   while(smoke.length&&elapsedTime-smoke[0].birth>1.05)smoke.shift();
   for(const a of smoke){a.x+=dt*.32;a.y+=dt*a.v}
 }
 function draw(){
   const w=canvas.width,h=canvas.height,p=pose(s),[l,b,base]=styles[id];
   const unit=overview?Math.min(w/148,h/100):Math.min(w/12.8,h/9.9);
   const bearing=overview?0:-angle(s,8)-.29;
   ctx.setTransform(1,0,0,1,0,0);
   ctx.fillStyle='#404d36';ctx.fillRect(0,0,w,h);
   ctx.translate(overview?w/2:w*.55,h*.52);
   ctx.scale(unit,unit);ctx.rotate(bearing);
   ctx.translate(overview?-67:-p.x,overview?-48:-p.y);
   if(overview){
     const meadow=ctx.createPattern(meadowPatch.canvas,'repeat');
     ctx.save();ctx.translate(-12,-10);ctx.scale(1/scale,1/scale);ctx.fillStyle=meadow;
     ctx.fillRect(-8000,-8000,20000,20000);ctx.restore();
   }
   ctx.drawImage(road.canvas,-12,-10,164,122);
   if(!overview){
     ctx.save();ctx.scale(.009,.009);ctx.fillStyle=grit;
     ctx.fillRect((p.x-27)/.009,(p.y-27)/.009,54/.009,54/.009);ctx.restore();
   }
   for(let j=1;j<trail.length;j++){
     const t=trail[j];
     if(t.alpha<.04)continue;
     ctx.globalAlpha=.36*t.alpha*Math.min(1,j/28);
     ctx.beginPath();
     for(let k=0;k<2;k++){
       const a=trail[j-1].wheels[k],z=t.wheels[k];
       ctx.moveTo(a.x,a.y);ctx.lineTo(z.x,z.y);
     }
     stroke(ctx,'#080909',.235);
   }
   ctx.globalAlpha=1;
   for(const a of smoke){
     const age=elapsedTime-a.birth,r=a.size+age*1.1;
     ctx.globalAlpha=.22*(1-age/1.05);
     ctx.drawImage(puff.canvas,a.x-r,a.y-r,r*2,r*2);
   }
   ctx.globalAlpha=1;
   ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.yaw);
   ctx.save();ctx.shadowColor='#0009';ctx.shadowBlur=unit*.19;ctx.shadowOffsetX=unit*.08;ctx.shadowOffsetY=unit*.17;
   ctx.fillStyle='#0a0b0c';ctx.beginPath();ctx.roundRect(-l/2,-b/2,l,b,.42);ctx.fill();ctx.restore();
   for(const side of [-1,1]){
     ctx.save();ctx.translate(base*.49,side*b*.446);ctx.rotate(p.steer);
     ctx.fillStyle='#111215';ctx.fillRect(-.365,-.137,.73,.274);
     ctx.fillStyle='#494b4f';ctx.fillRect(-.30,side*.098,.60,.022);ctx.restore();
   }
   ctx.drawImage(models[id],-l*462/820,-b*230/384,l*924/820,b*460/384);
   ctx.restore();
   pace.textContent=Math.round(speed(s)*3.6);
   map.setTransform(1,0,0,1,0,0);map.clearRect(0,0,320,220);
   map.translate(10,2);map.scale(2.2,2.2);
   path(map,points);stroke(map,'#fff9',2.5);
   map.beginPath();map.arc(p.x,p.y,4.3,0,tau);map.fillStyle='#fa2335';map.fill();stroke(map,'white',1.25);
 }
 function resize(){
   const box=panel.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,2,2000/box.width);
   canvas.width=Math.round(box.width*dpr);canvas.height=Math.round(box.height*dpr);draw();
 }
 function loop(t){
   const dt=previous?Math.min(.065,(t-previous)/1000):0;
   previous=t;
   // Present the lap in slow motion for a clear view of the steering correction.
   const ahead=carAt(s+.25),here=carAt(s-.25);
   const dist=speed(s)*dt*.62*.5/Math.max(.25,Math.hypot(ahead.x-here.x,ahead.y-here.y));
   s+=dist;elapsedTime+=dt;
   if(s>=entry+length)choose((id+1)%cars.length);
   effects(pose(s),dt);draw();
   raf=requestAnimationFrame(loop);
 }
 function sync(){
   cancelAnimationFrame(raf);previous=0;
   run.title=running?'Pause drift':'Play drift';
   run.setAttribute('aria-label',run.title);
   run.innerHTML='<svg viewBox="0 0 24 24" style="fill:currentColor;stroke:none"><path d="'+(running?'M6 4h4v16H6zM14 4h4v16h-4z':'M6 3v18l15-9z')+'"/></svg>';
   if(running&&visible&&!document.hidden&&!$('dialog[open]'))raf=requestAnimationFrame(loop);
 }
 function choose(i){
   id=i;s=entry;lastTrail=-10;elapsedTime=0;smoke.length=trail.length=0;
   $('#driver').textContent=cars[id].name;
   $('#driverYear').textContent=cars[id].year+'  /  '+cars[id].code;
   [...garage.children].forEach((btn,j)=>btn.setAttribute('aria-pressed',j===id));
   draw();
 }
 garage.innerHTML=cars.map((car,i)=>'<button data-id="'+i+'">'+car.short+'</button>').join('');
 garage.onclick=e=>{if(e.target.dataset.id!==undefined)choose(+e.target.dataset.id)};
 const views=$$('#views button');
 views.forEach((b,i)=>b.onclick=()=>{
   overview=!!i;
   views.forEach(el=>el.setAttribute('aria-pressed',el===b));
   draw();
 });
 run.onclick=()=>{running=!running;sync()};
 $('#replay').onclick=()=>{choose(id);running=true;sync()};
 new ResizeObserver(resize).observe(panel);
 new IntersectionObserver(entries=>{
   visible=entries[0].isIntersecting;sync();
 },{threshold:0}).observe(panel);
 document.addEventListener('visibilitychange',sync);
 document.addEventListener('close',sync,true);
 document.addEventListener('click',e=>{if(e.target.closest('.compare'))sync()});
 motion.addEventListener('change',()=>{running=!motion.matches;sync()});
 choose(id);resize();sync();
 return i=>{choose(i);running=!motion.matches;sync()};
})();
