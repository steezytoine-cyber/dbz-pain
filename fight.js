const forms=[{version:'Cell Games Teen Gohan',start:0,path:['BASE','SUPER SAIYAN','SUPER SAIYAN 2']},{version:'Vegeta Z through Super',start:0,path:['BASE','SUPER SAIYAN','SUPER VEGETA','SUPER SAIYAN 2','SUPER SAIYAN GOD','SUPER SAIYAN BLUE','BLUE EVOLVED','ULTRA EGO']}]
const canvas=document.querySelector('canvas'),c=canvas.getContext('2d'),names=['TEEN GOHAN','VEGETA'],floor=235
const stages=[{id:'wasteland',name:'ROCKY WASTELAND'},{id:'harbor',name:'SUNSET OVERPASS'}]
let pending={},practice=false,mode='menu',pick=0,stageId=0,crt=true,P=[],shots=[],fx=[],tiles=[],craters=[],scorches=[],debris=[],rings=[],film=null,t=0,beat=0,freeze=0,shake=0,keys={},old={},stickX=0,stickY=0,mute=false,audio,paused=false
function syncStageUi(){const el=document.getElementById?.('stageTag');if(el)el.textContent=stages[stageId].name+'  /  0'+(stageId+1)}
function cycleStage(){stageId=(stageId+1)%stages.length;syncStageUi();sfx('select')}
function toggleCrt(){crt=!crt;const el=document.getElementById?.('crtBtn');if(el)el.textContent=crt?'V · CRT ON':'V · CRT OFF'}
// Original Foley layers. Separate noise stream keeps combat randomness independent.
let master,noise,limiter
function wake(){
 if(!audio){
 audio=new AudioContext({latencyHint:'interactive'})
 master=audio.createGain();limiter=audio.createWaveShaper()
 limiter.curve=Float32Array.from({length:4097},(_,i)=>.88*Math.tanh((i/2048-1)*1.45))
 master.connect(limiter).connect(audio.destination)
 noise=audio.createBuffer(1,audio.sampleRate*2,audio.sampleRate)
 const data=noise.getChannelData(0);let seed=17
 for(let i=0;i<data.length;i++){seed=Math.imul(1664525,seed)+1013904223|0;data[i]=seed/2147483648}
 }
 if(audio.state==='suspended')audio.resume()
}
function sfx(kind){
 if(!audio||mute)return
 const now=audio.currentTime, jitter=.96+.08*(now*73%1)
 function layer(delay,duration,attack,volume,from,to,q=0){
 const at=now+delay,end=at+duration,g=audio.createGain()
 let source=q?audio.createBufferSource():audio.createOscillator(),node=source
 if(q){
 source.buffer=noise;node=audio.createBiquadFilter();node.type='bandpass';node.Q.value=q
 source.connect(node)
 }
 node.frequency.setValueAtTime(from*jitter,at)
 node.frequency.exponentialRampToValueAtTime(to*jitter,at+duration*.66)
 g.gain.setValueAtTime(0,at);g.gain.linearRampToValueAtTime(volume,at+attack)
 g.gain.exponentialRampToValueAtTime(.0001,end)
 node.connect(g).connect(master)
 if(q)source.start(at,now%.7);else source.start(at)
 source.stop(end+.005)
 }
 function hit(power){
 layer(0,.095,.001,.58*power,5700,1350,.65)
 layer(.004,.17,.003,.56*power,1250,310,1)
 layer(.009,.31,.005,.44*power,151,45)
 layer(.015,.25,.004,.24*power,325,81)
 layer(.044,.31,.009,.21*power,580,135,.8)
 }
 switch(kind){
 case 'rush':
 layer(0,.24,.066,.35,430,1550,.75);layer(.023,.21,.058,.39,950,162,.85);break
 case 'swish':layer(0,.125,.029,.23,1600,380,.7);break
 case 'light':layer(0,.085,.001,.38,3400,870,.85);layer(.003,.13,.003,.23,243,98);break
 case 'heavy':hit(.94);break
 case 'block':
 case 'perfect':
 layer(0,.115,.002,.55,630,265,1.2);layer(.012,.12,.002,.31,980,450,2);layer(.002,.12,.002,.17,174,112)
 if(kind==='perfect'){layer(0,.19,.002,.62,6800,1900,2);layer(.012,.26,.002,.33,2850,2000,6)}
 break
 case 'land':
 hit(.52)
 for(let j=0;j<5;j++)layer(.038+j*.022,.09,.002,.15,1500+j*480,920,1)
 layer(.05,.31,.044,.22,1750,450,.7);break
 case 'blast':layer(0,.44,.02,.48,2750,235,.8);layer(.01,.35,.02,.24,175,49);break
 case 'rise':layer(0,.79,.54,.41,120,1600,.65);layer(0,.76,.47,.18,41,88);break
 case 'reveal':hit(.78);layer(0,1,.064,.37,840,95,.6);break
 case 'plant':
 case 'weight':
 case 'touchdown':{
 const level=kind==='touchdown'?1:kind==='plant'?.46:.31
 // Compressed leather, then the sole settling across grit. No pitched oscillator.
 layer(0,.19,.007,.53*level,182,103,.82)
 layer(.009,.126,.006,.29*level,470,290,.65)
 layer(.021,.16,.016,.096*level,2150,710,.63)
 if(kind==='touchdown')layer(.058,.24,.017,.14,950,240,.65)
 break
 }
 case 'brake':
 case 'skid':{
 const slide=kind==='skid'
 layer(0,slide?.33:.19,.023,slide?.23:.123,1130,250,.55)
 layer(.027,slide?.24:.15,.025,slide?.08:.036,3150,940,.75)
 layer(.04,.15,.013,.15,255,148,.71)
 break
 }
 case 'start':hit(.36);break
 case 'select':layer(0,.08,.002,.16,1600,420,1)
 }
}
const map={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',KeyJ:'jab',KeyI:'heavy',KeyK:'evade',KeyL:'skill',KeyU:'guard',KeyO:'super',Enter:'go',KeyR:'reset',Escape:'menu',KeyM:'mute',KeyP:'practice',KeyV:'crt',KeyS:'stage'}
onkeydown=e=>{if(map[e.code]){e.preventDefault();wake();keys[map[e.code]]=true}}
onkeyup=e=>keys[map[e.code]]=false
onblur=()=>{keys={};paused=mode==='fight'}
onfocus=()=>paused=false
function input(){
 let k={...keys},p=Array.from(navigator.getGamepads?.()||[]).find(Boolean)
 pad.textContent=p?'PAD 01 · '+(p.mapping==='standard'?'CONNECTED':'RAW'):'KEYBOARD'
 if(p){
 const raw=p.mapping!=='standard'
 ;(raw?['jab','evade','skill','heavy']:['evade','skill','jab','heavy']).concat(['guard','super','','','menu','go','','','up','down','left','right']).forEach((a,i)=>{if(a&&p.buttons[i]?.pressed)k[a]=true})
 // DualSense left-stick hysteresis: engage at 0.50, release below 0.24 to prevent accidental hover dashes
 const ax=p.axes[0]||0,ay=p.axes[1]||0
 if(stickX===0){if(ax>.50)stickX=1;else if(ax<-.50)stickX=-1}
 else if((stickX>0&&ax<.24)||(stickX<0&&ax>-.24))stickX=ax>.50?1:ax<-.50?-1:0
 if(stickY===0){if(ay>.50)stickY=1;else if(ay<-.50)stickY=-1}
 else if((stickY>0&&ay<.24)||(stickY<0&&ay>-.24))stickY=ay>.50?1:ay<-.50?-1:0
 if(stickX>0)k.right=true;else if(stickX<0)k.left=true
 if(stickY>0)k.down=true;else if(stickY<0)k.up=true
 if(Object.values(k).some(Boolean))wake()
 }else{stickX=stickY=0}
 for(let a of Object.keys(k))if(k[a]&&!old[a])k['$'+a]=true
 old=k;return k
}
function help(){tips.innerHTML=pick?'<i>L / ○</i> Tap shot · hold for charged pressure<br><i>O / R1</i> Full meter · transform before they interrupt<br>Powered · double tap after heavy connects':'<i>L / ○</i> Feint · counter after perfect guard<br>Then <i>□</i> chain · <i>△</i> slam · <i>×</i> escape · idle to guard<br><i>O / R1</i> Transform twice · <i>L1 + R1 / U + O</i> reverse'}
help()
function menu(){pending={};mode='menu';film=null;P=[];fx=[];shots=[];tiles=[];craters=[];scorches=[];debris=[];rings=[];help()}
function fighter(id,x,f){return {id,x,f,y:0,v:0,hp:100,trail:100,m:50,a:'idle',n:0,d:0,ss:forms[id].start,parry:0,window:0,tap:-99,msg:'',ttl:0,rag:0,wounds:{head:0,torso:0,arms:0,legs:0},marks:[],dmgVer:0,ai:30,dir:0,lock:0,vx:0,chase:0,combo:0,comboTtl:0,comboDmg:0,wb:false,gb:false,airDone:false}}
function addMark(q,zone,kind,heavy){
 q.wounds[zone]=Math.min(6,(q.wounds[zone]||0)+(heavy?2:1))
 q.marks.push({zone,ox:(Math.random()-.5)*1.7,oy:(Math.random()-.5)*1.6,rot:(Math.random()-.5)*1.3,kind,heavy:!!heavy,seed:(Math.random()*997)|0})
 if(q.marks.length>18)q.marks.shift()
 q.dmgVer++
}
function pickHitZone(p,q,a){
 if(q.y>p.y+18)return Math.random()<.72?'legs':'torso'
 if(q.a==='low')return a==='launch'||a==='three'?'head':Math.random()<.55?'arms':'legs'
 if(a==='launch'||a==='pursuit'||a==='reverse')return Math.random()<.68?'head':'torso'
 if(a==='three')return Math.random()<.62?'head':'torso'
 if(a==='jab')return Math.random()<.55?'arms':Math.random()<.65?'head':'torso'
 if(a==='two')return Math.random()<.55?'torso':'arms'
 if(a==='heavy'||a==='slam')return Math.random()<.65?'torso':Math.random()<.55?'head':'legs'
 if(a==='big'||a==='shot')return Math.random()<.6?'torso':'head'
 return 'torso'
}
function spawnDebris(x,y,n=8,power=1,rise=false){
 for(let i=0;i<n;i++){
  debris.push({
   x:x+(Math.random()-.5)*(rise?56:22),
   y:y-(rise?Math.random()*4:2),
   u:rise?(Math.random()-.5)*.45:(Math.random()-.5)*5.4*power,
   v:rise?-(.6+Math.random()*1.4):-(2.2+Math.random()*4.2*power),
   s:2+Math.random()*3.2*(rise?.75:power),
   r:Math.random()*6.28,
   vr:(Math.random()-.5)*.32,
   rise,
   l:rise?26+Math.random()*20:32+Math.random()*24
  })
 }
 if(debris.length>90)debris.splice(0,debris.length-90)
}
function addRing(x,y,maxR,col='#e8cfa0',w=2){
 rings.push({x,y,r:6,maxR,col,w,l:14,maxL:14})
}
function addCrater(x,depth=1){
 const near=craters.find(c=>Math.abs(c.x-x)<22)
 if(near){near.depth=Math.min(3,near.depth+depth);near.r=Math.min(34,near.r+5)}
 else{
  craters.push({x:Math.max(26,Math.min(486,x)),r:15+depth*5,depth:Math.min(3,depth),seed:(Math.random()*997)|0})
  if(craters.length>14)craters.shift()
 }
}
function addScorch(x,r=18){
 scorches.push({x:Math.max(24,Math.min(488,x)),r,seed:(Math.random()*997)|0})
 if(scorches.length>10)scorches.shift()
}
function start(){menu();mode='fight';P=[fighter(pick,163,1),fighter(1-pick,349,-1)];beat=freeze=shake=0;sfx('start')}
function act(p,a,d=0){if(a!=='two')p.chain=false;Object.assign(p,{a,d,n:0,used:false,hit:false})}
function say(p,msg,d=42){p.msg=msg;p.ttl=d}
function burst(x,y,color,n=12,s=1,dir=0,hard=false){while(n--)fx.push({x,y,u:(Math.random()-.5)*8*s+dir*2.4,v:-Math.random()*5*s,color,l:12+Math.random()*12,dir,hard})}
function crack(p){
 let i=Math.floor(p.x/32);tiles[i]=Math.min(2,(tiles[i]||0)+1)
 addCrater(p.x,tiles[i])
 spawnDebris(p.x,floor,12,1.15,false)
 addRing(p.x,floor,42,'#d9b98c',2.2)
 addMark(p,Math.random()<.6?'legs':'torso','scuff',true)
 burst(p.x,floor,'#d9b584',24,1);fx.splice(-12);shake=4;sfx('land')
}
const moves={pursuit:[10,25,60,8],jab:[5,16,58,4],two:[4,17,61,4],three:[6,24,69,8],heavy:[17,39,75,14],launch:[12,35,65,9],counter:[5,36,99,8],slam:[8,34,88,16],ajab:[4,15,64,4],atwo:[4,17,66,5],asmash:[7,25,68,9]}
const dist=(p,q)=>Math.abs(q.x-p.x),free=p=>['idle','walk','low','guard'].includes(p.a)
function cpu(p,q){
 if(p.chase>0&&p.chase===8&&Math.random()<.55)return {$up:true}
 if(q.a==='pursuit'&&q.n===6&&Math.random()<.35)return {evade:true}
 let k={},r=dist(p,q),tow=p.f===1?'right':'left'
 if(--p.ai<=0&&free(p)){
 let z=Math.random();p.ai=12+Math.random()*16
 if(p.m>=100&&((p.id&&p.ss<forms[p.id].path.length-1&&r>95)||(!p.id&&(moves[q.a]||p.ss<forms[p.id].path.length-1&&r>95)))){k.$super=true;k.guard=!p.id&&!!moves[q.a]}
 else if(p.window&&!p.id)k.$skill=true
 else if(moves[q.a]&&z<.55)p.block=22
 else if(r>68&&p.id&&z<.32){k.$skill=true;p.hold=z<.12?40:3}
 else if(r<=68)k[z<.48?'$heavy':z<.87?'$jab':'$evade']=true
 }
 if(k.$super)return k
 if(p.block>0){p.block--;k.guard=true}
 else if(r>50)k[tow]=true
 if(p.hold>0){p.hold--;k.skill=true}
 if(p.a==='counter'&&p.n===20)k.$heavy=true
 return k
}
function control(p,q,k){
 const wasAir=p.y>0,was=p.a,age=p.n,oldDir=p.stepDir
 let dir=+!!k.right-!!k.left
 if(p.chase>0){
  if(k.$up&&p.hit&&q.fall&&q.y>0){
   p.v=p.a==='launch'?8.65:3.9;p.vx=0
   act(p,'pursuit',25);p.chase=0;p.ttl=0
   say(q,'× / K  EVADE',10)
  }else p.chase--
 }
 p.n++;p.ttl--;p.window--;p.parry--;p.lock--
 if(q.a==='pursuit'&&q.n>=5&&q.n<=10&&p.a==='hurt'&&p.fall&&k.evade){
  act(p,'evade',16);p.dir=dir||-p.f;p.fall=false;p.ttl=0
 }
 if(p.a==='dash'&&p.n>=5&&(k.guard||k.$up||k.$jab||k.$heavy||dir===-p.dir))act(p,'idle')
 if(p.d&&p.n>=p.d){
 if(p.a==='counter'&&p.hit){
 // Only a character with an explicit list of opponent versions can use this animation.
 if(forms[p.id].wristAgainst?.includes(forms[q.id].version))act(p,'wrist',52)
 else act(p,'guard',12)
 }
 else act(p,'idle')
 }
 
 if(p.a==='charge'&&(!k.skill||p.n>=65)){
 let big=p.n>=(p.ss>=5?10:p.ss>=3?17:30)
 shots.push({owner:p,x:p.x+p.f*27,y:floor-p.y-43,f:p.f,big})
 act(p,'cast',big?24:17);sfx('blast')
 }
 if(p.a==='counter'&&p.hit){
 if(k.$jab)act(p,'jab',16)
 else if(k.$heavy)act(p,'slam',34)
 else if(k.$evade){act(p,'evade',20);p.dir=dir||-p.f}
 }
 if(['jab','two'].includes(p.a)&&k.$jab&&p.n>=4)p.chain=true
 if(p.chain&&['jab','two'].includes(p.a)&&p.n>=9){act(p,p.a==='jab'?'two':'three',p.a==='jab'?17:24);p.chain=false}
 // Hyper DBZ / Capcom ground chain cancels on hit: jab/two -> heavy or launch; three -> launch or jump-cancel
 if(['jab','two'].includes(p.a)&&p.hit&&p.n>=8&&!p.y){
  if(k.$heavy){let a=k.down?'launch':'heavy';act(p,a,moves[a][1])}
 }else if(p.a==='three'&&p.hit&&p.n>=10&&!p.y){
  if(k.$heavy&&k.down)act(p,'launch',moves.launch[1])
  else if(k.$up){act(p,'idle');p.v=p.ss===4?9.45:8.15;p.vx=p.f*2.6;p.tap=-99}
 }
 // Air Rave combo chains (after jumping or landing a pursuit kick)
 if(p.y>0&&!p.fall){
  if(p.a==='pursuit'&&p.hit&&p.n>=13){
   if(k.$jab)act(p,'ajab',moves.ajab[1])
   else if(k.$heavy)act(p,'asmash',moves.asmash[1])
  }else if(p.a==='ajab'&&p.hit&&p.n>=7){
   if(k.$jab)act(p,'atwo',moves.atwo[1])
   else if(k.$heavy)act(p,'asmash',moves.asmash[1])
  }else if(p.a==='atwo'&&p.hit&&p.n>=8){
   if(k.$jab||k.$heavy)act(p,'asmash',moves.asmash[1])
  }
 }
 let dash=false
 if(k.$left||k.$right){dash=dir&&dir===p.last&&beat-p.tap<15;p.last=dir;p.tap=dash?-99:beat}
 if(p.ss&&p.id&&p.a==='heavy'&&p.hit&&dash){act(p,'dash',11);p.dir=dir}
 if(free(p)){
 p.chain=false;p.wb=false;p.gb=false
 if(k.guard&&!p.y&&!(k.$super&&!p.id)&&!(k.$skill&&p.window&&!p.id&&p.window>0)){
 if(p.a!=='guard'&&p.lock<=0){p.parry=!p.id&&p.ss?11:7;p.lock=23}
 if(p.a!=='guard'||p.d)act(p,'guard')
 }else if(k.$super&&!p.y){
 if(p.m<100)say(p,'NEED FULL METER')
 else if(!k.guard&&p.ss<forms[p.id].path.length-1)act(p,'wind',42)
 else if(!p.id&&k.guard){
 if((moves[q.a]&&!q.used&&dist(p,q)<110)||shots.some(s=>s.owner===q&&Math.abs(s.x-p.x)<90)){cinema(p,'reverse');return}
 else say(p,'WAIT FOR ATTACK')
 }else say(p,'MAX FORM')
 }else if(k.$skill&&!p.id&&p.window>0){act(p,'counter',36);p.window=0;p.x=q.x-p.f*43;p.ttl=0}
 else if(k.$evade){act(p,'evade',19);p.dir=dir||-p.f;if(k.up&&!p.y)p.v=6}
 else if(k.$jab){
  if(p.y>0&&!p.airDone){act(p,'ajab',moves.ajab[1]);p.airDone=true}
  else if(!p.y)act(p,'jab',16)
 }
 else if(k.$heavy){
  if(p.y>0&&!p.airDone){act(p,'asmash',moves.asmash[1]);p.airDone=true}
  else if(!p.y){let a=k.down?'launch':'heavy';act(p,a,moves[a][1])}
 }
 else if(k.$skill&&!p.y)act(p,p.id?'charge':'feint',p.id?0:15)
 else if(dash&&!p.y){act(p,'dash',11);p.dir=dir}
 else{
 if(k.$up&&!p.y){p.v=p.ss===4?9.45:8.15;p.vx=dir*2.85;p.tap=-99}
 let a=k.down&&!p.y?'low':dir?'walk':'idle'
 if(a!==p.a&&!(p.a==='guard'&&p.d&&a==='idle'&&!p.v))act(p,a)
 if(a!=='low'&&!p.y&&!p.v)p.x+=dir*(p.ss>=4?2.85:p.ss===2?(p.id?1.8:2.7):2.1+p.ss*.2)*(dir===p.f?1:.88)
 }
 }
 if(p.a==='pursuit'&&p.n<=9)p.x+=p.f*Math.min(7,Math.max(0,dist(p,q)-45))
 if(['ajab','atwo','asmash'].includes(p.a)&&p.n<=4&&dist(p,q)>42)p.x+=p.f*Math.min(4.2,dist(p,q)-42)
 if((p.y||p.v)&&!p.fall&&(free(p)||['ajab','atwo','asmash'].includes(p.a))){
  p.vx=dir?p.vx+Math.max(-.57,Math.min(.57,dir*2.85-p.vx)):p.vx*.84
  p.x+=p.vx
 }
 if((p.y||p.v)&&p.fall&&p.vx){p.x+=p.vx;p.vx*=.95}
 if(['dash','evade'].includes(p.a)){p.x+=p.dir*(p.a==='dash'?(p.dir===p.f?7:5.6)*(1-p.n*.055):!p.id&&p.ss===2?5:3.5);if(p.n%3===0)burst(p.x,floor,'#ffdab1',3,.55)}
 if(p.a==='wind'){burst(p.x+Math.random()*50-25,floor,'#e6c36e',2);if(t%3===0)spawnDebris(p.x,floor,2,.8,true)}
 if(p.y||p.v){
  const grav=['ajab','atwo'].includes(p.a)&&p.hit?.22:.45
  p.y+=p.v;p.v-=grav
  if(p.y<=0){
   const impactV=p.v
   p.y=p.v=p.vx=0;p.airDone=false
   if(!p.fall){
    if(['ajab','atwo','asmash'].includes(p.a))act(p,'idle')
    sfx('touchdown')
   }else if(impactV<=-7.2&&!p.gb){
    // Ground bounce off brutal air spike / slam (once per combo)
    p.gb=true;crack(p);p.y=4;p.v=6.4;p.fall=true;act(p,'hurt',30);say(p,'GROUND BOUNCE!',28)
   }else if(k.evade){
    // Wakeup tech roll escape on landing
    p.fall=false;p.wb=p.gb=false;act(p,'evade',15);p.dir=dir||-p.f;addRing(p.x,floor,28,'#8be8f0',1.6);say(p,'TECH!',24);sfx('skid')
   }else{
    crack(p);p.fall=false;act(p,'down',16)
   }
  }
 }
 if(!wasAir&&!p.y&&!p.v){
  if(was==='walk'&&p.a==='idle'&&age>=6)sfx('brake')
  if((was==='dash'||was==='evade')&&was!==p.a)sfx('skid')
  if(p.a==='walk'){
   if(was!=='walk'||dir!==oldDir)p.stride=0
   p.stepDir=dir
   if((dir>0?p.x<482:p.x>30)&&!(dir===p.f&&dist(p,q)<=37)){
    p.stride++
    if(p.stride%24===5)sfx('plant')
    if(p.stride%24===17)sfx('weight')
   }
  }
 }
}
function cinema(p,type){film={p,type,n:0};shots=[];p.m=0;sfx('rise')}
function spacing(){
 for(let p of P)p.x=Math.min(482,Math.max(30,p.x))
 let [l,r]=P.slice().sort((a,b)=>a.x-b.x)
 if(r.x-l.x<37){l.x=Math.max(30,Math.min(445,(l.x+r.x-37)/2));r.x=l.x+37}
 if(free(l))l.f=1;if(free(r))r.f=-1
}
// Shared tiers keep equivalent forms even. Use one difference, never stacked buffs.
const powerByForm={'BASE':0,'SUPER SAIYAN':5,'SUPER VEGETA':7,'SUPER SAIYAN 2':10,
 'SUPER SAIYAN GOD':12,'SUPER SAIYAN BLUE':14,'BLUE EVOLVED':16,'ULTRA EGO':18}
function strikeDamage(p,q,base){
 const attacker=forms[p.id].path[p.ss], defender=forms[q.id].path[q.ss]
 const gap=(powerByForm[attacker]??0)-(powerByForm[defender]??0)
 const surge=attacker==='ULTRA EGO'&&gap>0?4*(1-p.hp/100):0
 const percent=Math.max(-18,Math.min(22,gap+surge))
 return Math.max(1,Math.round(base*(100+percent)/100))
}
function damage(p,q,a,dmg){
 if((q.a==='evade'&&q.n<15)||(q.a==='feint'&&q.n<6)||(q.a==='down'&&q.n>=10))return
 if(q.a==='guard'){
 if(q.parry>0){q.window=29;q.parry=0;say(q,q.id?'PERFECT':'PERFECT  + ○',29);act(p,'stun',30);q.m=Math.min(100,q.m+25);freeze=7;sfx('perfect');burst(q.x,floor-52,'#65ffff',25,1,-p.f,true)}
 else{q.x+=p.f*5;burst(q.x,floor-46,'#90dbff',10,1,-p.f,false);sfx('block');q.m=Math.min(100,q.m+6)}
 return
 }
 p.hit=true
 let counterHit=!!moves[q.a]&&!q.used&&q.n<moves[q.a][0]
 let hard=['heavy','slam','launch','big','reverse','three','asmash'].includes(a)
 const inCombo=q.a==='hurt'||q.a==='stun'||q.a==='down'
 const nextHits=inCombo?p.combo+1:1
 const scale=nextHits<=2?1:Math.max(.45,1-(nextHits-2)*.11)
 let dealt=Math.max(1,Math.round(strikeDamage(p,q,dmg)*scale))
 q.hp=Math.max(practice?1:0,q.hp-dealt);q.rag=Math.max(q.rag,+(q.hp<=70)+ +(q.hp<=35))
 const zone=pickHitZone(p,q,a)
 const dmgKind=(a==='big'||a==='shot')?'scorch':(hard&&(zone==='torso'||zone==='legs')?'tear':(zone==='head'?'cut':'scuff'))
 addMark(q,zone,dmgKind,hard)
 if(a==='big'){addScorch(q.x,24);spawnDebris(q.x,floor,8,.95,false)}
 if(hard&&q.y<16){addRing(q.x,floor,32,'#d4b483',1.6);spawnDebris(q.x,floor,5,.75,false)}
 if(inCombo){p.combo++;p.comboDmg+=dealt}else{p.combo=1;p.comboDmg=dealt}
 p.comboTtl=78
 for(let f of [p,q])f.m=Math.min(100,f.m+dmg*5+(f===p?8:5))
 q.chase=q.vx=0
 if((a==='launch'||a==='heavy')&&!p.y&&!q.y){
  p.chase=a==='launch'?13:8;say(p,'↑  PURSUE',p.chase)
 }else if(counterHit){say(p,'COUNTER!',34)}
 act(q,'hurt',a==='counter'?44:hard?26:16)
 q.x+=p.f*(a==='counter'?5:hard?27:a==='ajab'||a==='atwo'?4:3)
 if(a==='ajab'||a==='atwo'){
  // Anime air-hover stall so multi-hit Air Rave strings connect cleanly
  p.v=Math.max(p.v,2.5);q.y=Math.max(8,q.y);q.v=Math.max(q.v,3.4);q.fall=true
 }else if(a==='asmash'){
  p.v=Math.max(p.v,1.6);q.y=Math.max(14,q.y);q.v=-8.6;q.fall=true
 }else if(hard){q.y=Math.max(1,q.y);q.v=a==='launch'?9:a==='slam'?-9:4;q.fall=true}
 if(a==='slam')q.y=43
 if(a==='counter')say(p,'□  /  △  /  ×',30)
 // Corner Wall Bounce on heavy knockback into stage boundary (once per combo)
 if(['heavy','three','pursuit','big','counter'].includes(a)&&!q.wb&&(q.x<=34||q.x>=478)){
  q.wb=true;q.x=Math.max(30,Math.min(482,q.x))
  q.vx=-p.f*3.6;q.y=Math.max(14,q.y);q.v=6.2;q.fall=true;act(q,'hurt',32)
  spawnDebris(q.x,floor-q.y-36,8,1.1,false);addRing(q.x,floor,36,'#ffd88a',2.2)
  say(q,'WALL BOUNCE!',28);sfx('land');freeze=6;shake=4
 }
 freeze=Math.max(freeze,hard?6:3);shake=Math.max(shake,hard?3:0)
 burst(q.x,floor-q.y-43,'#fff4a8',hard?28:12,1,p.f,hard);fx.splice(hard?-10:-7);sfx(hard?'heavy':'light')
}
function tick(){
 t++;let k=input()
 if(k.$mute)(document.getElementById?.('muteBtn')||document.querySelectorAll('button')[3]).click()
 if(k.$crt)toggleCrt()
 if(k.$stage)cycleStage()
 if(k.$practice||mode==='menu'&&k.$heavy){practice=mode==='menu'||!practice;start();return}
 if(k.$menu){practice=false;menu();return}
 if(mode==='menu'){
 if(k.$left||k.$right){pick=1-pick;help();sfx('select')}
 if(k.$guard||k.$super)cycleStage()
 if(k.$go||k.$evade||k.$jab){practice=false;start()}
 return
 }
 if(k.$reset||mode==='end'&&(k.$go||k.$evade)){start();return}
 if(mode==='end'||paused)return
 if(freeze>0){freeze--;for(let a of ['jab','heavy','evade','skill','super','up'])if(k['$'+a])pending[a]=true;return}
 for(let a in pending)k['$'+a]=true;pending={}
 fx=fx.filter(f=>{f.x+=f.u;f.y+=f.v;f.v+=.32;return --f.l>0})
 debris=debris.filter(d=>{
  d.x+=d.u;d.y+=d.v;d.r+=d.vr
  if(d.rise){d.v-=.018;d.u*=.97}
  else{
   d.v+=.28
   if(d.y>=floor){d.y=floor;d.v*=-.34;d.u*=.68;d.vr*=.6}
  }
  return --d.l>0
 })
 rings=rings.filter(r=>{r.r+=(r.maxR-r.r)*.26;return --r.l>0})
 if(film){
 let {p,type}=film,q=P.find(x=>x!==p)
 if(++film.n===35){
 if(type==='gold'){p.ss++;addCrater(p.x,2);addScorch(p.x,28);spawnDebris(p.x,floor,16,1.35,false);addRing(p.x,floor,68,(typeof tints!=='undefined'&&tints[p.ss])||'#e6b83a',2.8)}
 burst(p.x,floor-25,'#ffda45',60,2);sfx('reveal')
 }
 if(film.n>=88){
 if(type==='reverse'){act(q,'idle');damage(p,q,'reverse',28);freeze=0;p.m=0}
 let left=p.x<q.x
 for(let f of P){act(f,'idle');f.x=(f===p)===left?165:347;f.y=f.v=f.vx=f.chase=f.window=f.parry=0;f.fall=false;f.ai=28;f.tap=-99;f.hold=f.block=f.ttl=0}
 spacing();film=null;if(!q.hp)mode='end'
 }
 return
 }
 for(let f of P){
  f.m=practice?100:Math.min(100,f.m+.38)
  if(f.trail>f.hp)f.trail=Math.max(f.hp,f.trail-.42)
  else f.trail=f.hp
  if(f.comboTtl>0)f.comboTtl--;else f.combo=f.comboDmg=0
 }
 beat++
 shake=Math.max(0,shake-1)
 for(let p of P){let q=P[1-P.indexOf(p)];control(p,q,p===P[0]?k:practice?{}:cpu(p,q));if(film)return}
 spacing()
 for(let p of P){
 let q=P[1-P.indexOf(p)],m=moves[p.a]
 if(m&&p.n===m[0]-(m[0]>=7?5:2))sfx(m[0]>=7?'rush':'swish')
 if(m&&!p.used&&p.n>=m[0]&&p.n<m[0]+4&&dist(p,q)<=m[2]&&Math.abs(p.y-q.y)<(p.a==='launch'?77:48)&&(q.x-p.x)*p.f>0){
 p.used=true;damage(p,q,p.a,m[3])
 }
 }
 shots=shots.filter(s=>{
 s.x+=s.f*(s.owner.ss>=6?7:s.big?4:5);let q=P.find(x=>x!==s.owner)
 if(Math.abs(q.x-s.x)<(s.big?33:22)&&Math.abs(floor-q.y-42-s.y)<(s.big?47:33)&&q.a!=='low'){damage(s.owner,q,s.big?'big':'shot',s.big?15:6);return false}
 return s.x>0&&s.x<512
 })
 if(!P.some(p=>!p.hp)){let ready=P.find(p=>p.a==='wind'&&p.n>=40);if(ready)cinema(ready,'gold')}
 spacing();if(P.some(p=>!p.hp))mode='end'
}
