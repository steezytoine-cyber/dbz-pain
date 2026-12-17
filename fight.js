const forms=[{version:'Cell Games Teen Gohan',start:0,path:['BASE','SUPER SAIYAN','SUPER SAIYAN 2']},{version:'Vegeta Z through Super',start:0,path:['BASE','SUPER SAIYAN','SUPER VEGETA','SUPER SAIYAN 2','SUPER SAIYAN GOD','SUPER SAIYAN BLUE','BLUE EVOLVED','ULTRA EGO']}]
const canvas=document.querySelector('canvas'),c=canvas.getContext('2d'),names=['TEEN GOHAN','VEGETA'],floor=235
let pending={},practice=false,mode='menu',pick=0,P=[],shots=[],fx=[],tiles=[],film=null,t=0,beat=0,freeze=0,shake=0,keys={},old={},mute=false,audio,paused=false
function sound(a,b,d=.1,type='square',vol=.038){
 if(!audio||mute)return
 let o=audio.createOscillator(),g=audio.createGain(),n=audio.currentTime
 o.type=type;o.frequency.value=a;o.frequency.exponentialRampToValueAtTime(b,n+d);g.gain.value=vol;g.gain.exponentialRampToValueAtTime(.0001,n+d);o.connect(g).connect(audio.destination);o.start();o.stop(n+d)
}
function wake(){audio??=new AudioContext();if(audio.state==='suspended')audio.resume()}
const map={ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',KeyJ:'jab',KeyI:'heavy',KeyK:'evade',KeyL:'skill',KeyU:'guard',KeyO:'super',Enter:'go',KeyR:'reset',Escape:'menu',KeyM:'mute',KeyP:'practice'}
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
 if(Math.abs(p.axes[0])>.42)k[p.axes[0]>0?'right':'left']=true
 if(Math.abs(p.axes[1])>.42)k[p.axes[1]>0?'down':'up']=true
 if(Object.values(k).some(Boolean))wake()
 }
 for(let a of Object.keys(k))if(k[a]&&!old[a])k['$'+a]=true
 old=k;return k
}
function help(){tips.innerHTML=pick?'<i>L / ○</i> Tap shot · hold for charged pressure<br><i>O / R1</i> Full meter · transform before they interrupt<br>Powered · double tap after heavy connects':'<i>L / ○</i> Feint · counter after perfect guard<br>Then <i>□</i> chain · <i>△</i> slam · <i>×</i> escape · idle to guard<br><i>O / R1</i> Transform twice · <i>L1 + R1 / U + O</i> reverse'}
help()
function menu(){pending={};mode='menu';film=null;P=[];fx=[];shots=[];tiles=[];help()}
function fighter(id,x,f){return {id,x,f,y:0,v:0,hp:100,m:50,a:'idle',n:0,d:0,ss:forms[id].start,parry:0,window:0,tap:-99,msg:'',ttl:0,rag:0,ai:30,dir:0,lock:0}}
function start(){menu();mode='fight';P=[fighter(pick,163,1),fighter(1-pick,349,-1)];beat=freeze=shake=0;sound(220,880,.4)}
function act(p,a,d=0){if(a!=='two')p.chain=false;Object.assign(p,{a,d,n:0,used:false,hit:false})}
function say(p,msg,d=42){p.msg=msg;p.ttl=d}
function burst(x,y,color,n=12,s=1){while(n--)fx.push({x,y,u:(Math.random()-.5)*8*s,v:-Math.random()*5*s,color,l:12+Math.random()*12})}
function crack(p){
 let i=Math.floor(p.x/32);tiles[i]=Math.min(2,(tiles[i]||0)+1)
 burst(p.x,floor,'#ffc28c',24,1.5);shake=8;sound(125,21,.34,'sawtooth',.12)
}
const moves={jab:[5,16,58,4],two:[4,17,61,4],three:[6,24,69,8],heavy:[17,39,75,14],launch:[12,35,65,9],counter:[5,36,99,8],slam:[8,34,88,16]}
const dist=(p,q)=>Math.abs(q.x-p.x),free=p=>['idle','walk','low','guard'].includes(p.a)
function cpu(p,q){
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
 let dir=+!!k.right-!!k.left
 p.n++;p.ttl--;p.window--;p.parry--;p.lock--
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
 act(p,'cast',big?24:17);sound(big?800:520,72,.3,'sawtooth')
 }
 if(p.a==='counter'&&p.hit){
 if(k.$jab)act(p,'jab',16)
 else if(k.$heavy)act(p,'slam',34)
 else if(k.$evade){act(p,'evade',20);p.dir=dir||-p.f}
 }
 if(['jab','two'].includes(p.a)&&k.$jab&&p.n>=4)p.chain=true
 if(p.chain&&['jab','two'].includes(p.a)&&p.n>=9){act(p,p.a==='jab'?'two':'three',p.a==='jab'?17:24);p.chain=false}
 let dash=false
 if(k.$left||k.$right){dash=dir&&dir===p.last&&beat-p.tap<15;p.last=dir;p.tap=beat}
 if(p.ss&&p.id&&p.a==='heavy'&&p.hit&&dash){act(p,'dash',11);p.dir=dir}
 if(free(p)){
 p.chain=false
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
 else if(k.$jab)act(p,'jab',16)
 else if(k.$heavy){let a=k.down?'launch':'heavy';act(p,a,moves[a][1])}
 else if(k.$skill)act(p,p.id?'charge':'feint',p.id?0:15)
 else if(dash&&!p.y){act(p,'dash',11);p.dir=dir}
 else{
 if(k.$up&&!p.y)p.v=p.ss===4?10:8.8
 let a=k.down&&!p.y?'low':dir?'walk':'idle'
 if(a!==p.a&&!(p.a==='guard'&&p.d&&a==='idle'&&!p.v))act(p,a)
 if(a!=='low')p.x+=dir*(p.y?2:p.ss>=4?2.7:p.ss===2?(p.id?1.55:2.55):1.75+p.ss*.2)
 }
 }
 if(['dash','evade'].includes(p.a)){p.x+=p.dir*(p.a==='dash'?5:!p.id&&p.ss===2?5:3.5);if(p.n%3===0)burst(p.x,floor,'#ffdab1',3,.55)}
 if(p.a==='wind')burst(p.x+Math.random()*50-25,floor,'#ffdf81',2)
 if(p.y||p.v){p.y+=p.v;p.v-=.45;if(p.y<=0){p.y=p.v=0;if(p.fall){crack(p);p.fall=false;act(p,'hurt',16)}}}
}
function cinema(p,type){film={p,type,n:0};shots=[];p.m=0;sound(65,1050,.8,'triangle',.2)}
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
 if(q.a==='evade'&&q.n<15||q.a==='feint'&&q.n<6)return
 if(q.a==='guard'){
 if(q.parry>0){q.window=29;q.parry=0;say(q,q.id?'PERFECT':'PERFECT  + ○',29);act(p,'stun',30);q.m=Math.min(100,q.m+25);freeze=7;sound(1400,400,.3);burst(q.x,floor-52,'#65ffff',25)}
 else{q.x+=p.f*5;burst(q.x,floor-46,'#90dbff');sound(180,90);q.m=Math.min(100,q.m+6)}
 return
 }
 p.hit=true
 let hard=['heavy','slam','launch','big','reverse','three'].includes(a)
 q.hp=Math.max(practice?1:0,q.hp-strikeDamage(p,q,dmg));q.rag=Math.max(q.rag,+(q.hp<=70)+ +(q.hp<=35))
 for(let f of [p,q])f.m=Math.min(100,f.m+dmg*5+(f===p?8:5))
 act(q,'hurt',a==='counter'?44:hard?25:14)
 q.x+=p.f*(a==='counter'?5:hard?27:3)
 if(hard){q.y=Math.max(1,q.y);q.v=a==='launch'?9:a==='slam'?-9:4;q.fall=true}
 if(a==='slam')q.y=43
 if(a==='counter')say(p,'□  /  △  /  ×',30)
 freeze=hard?6:3;shake=hard?6:2;burst(q.x,floor-q.y-43,'#fff4a8',hard?28:12);sound(hard?200:320,32,.19,'sawtooth',.1)
}
function tick(){
 t++;let k=input()
 if(k.$mute)document.querySelectorAll('button')[3].click()
 if(k.$practice||mode==='menu'&&k.$heavy){practice=mode==='menu'||!practice;start();return}
 if(k.$menu){practice=false;menu();return}
 if(mode==='menu'){
 if(k.$left||k.$right){pick=1-pick;help();sound(420,270)}
 if(k.$go||k.$evade||k.$jab){practice=false;start()}
 return
 }
 if(k.$reset||mode==='end'&&(k.$go||k.$evade)){start();return}
 if(mode==='end'||paused)return
 if(freeze>0){freeze--;for(let a of ['jab','heavy','evade','skill','super'])if(k['$'+a])pending[a]=true;return}
 for(let a in pending)k['$'+a]=true;pending={}
 fx=fx.filter(f=>{f.x+=f.u;f.y+=f.v;f.v+=.32;return --f.l>0})
 if(film){
 let {p,type}=film,q=P.find(x=>x!==p)
 if(++film.n===35){
 if(type==='gold')p.ss++
 burst(p.x,floor-25,'#ffda45',60,2);sound(970,48,.65,'sawtooth',.12)
 }
 if(film.n>=88){
 if(type==='reverse'){act(q,'idle');damage(p,q,'reverse',28);freeze=0;p.m=0}
 let left=p.x<q.x
 for(let f of P){act(f,'idle');f.x=(f===p)===left?165:347;f.y=f.v=f.window=f.parry=0;f.fall=false;f.ai=28;f.tap=-99;f.hold=f.block=f.ttl=0}
 spacing();film=null;if(!q.hp)mode='end'
 }
 return
 }
 for(let f of P)f.m=practice?100:Math.min(100,f.m+.38)
 beat++;if(beat%10===0){let i=beat/10%16;sound([98,98,147,116][i>>2],52,.17,'triangle',.11);if(i%2)sound([392,466,523,587,698,587,523,349][i>>1],330,.13,'square',.014)}
 shake=Math.max(0,shake-1)
 for(let p of P){let q=P[1-P.indexOf(p)];control(p,q,p===P[0]?k:practice?{}:cpu(p,q));if(film)return}
 spacing()
 for(let p of P){
 let q=P[1-P.indexOf(p)],m=moves[p.a]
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
