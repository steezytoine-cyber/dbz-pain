const ink='#14132d',white='#fff7da',gold='#ffcd54',ice='#75ffed',red='#ff5864'
function box(x,y,w,h,col){c.fillStyle=col;c.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))}
function poly(col,...v){
 c.fillStyle=col;c.beginPath();for(let i=0;i<v.length;i+=2)c.lineTo(Math.round(v[i]),Math.round(v[i+1]));c.closePath();c.fill()
}
const art={},sprites=new Map()
function label(s,x,y,size=10,col=white,align='center',slant=true){
 c.save();c.textAlign=align;c.font=(slant?'italic ':'')+'1000 '+size+'px Arial';c.lineJoin='round';c.lineWidth=size*.16;c.strokeStyle='#0a091c';c.strokeText(s,x,y);c.fillStyle=col;c.fillText(s,x,y);c.restore()
}
function grad(y,h,...colors){let g=c.createLinearGradient(0,y,0,y+h);colors.forEach((a,i)=>g.addColorStop(i/(colors.length-1),a));return g}
function glow(x,y,r,color){
 let g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)
}
function ellipse(x,y,w,h,color){c.fillStyle=color;c.beginPath();c.ellipse(x,y,w,h,0,0,7);c.fill()}
async function loadArt(){
 await Promise.all(['gohan','vegeta','harbor','gohan-ss','vegeta-ss'].map(async name=>{
 let im=art[name]=new Image();im.src=name==='vegeta-ss'?paletteSource:'assets/'+name+'.png';await im.decode()
 }))
}
// Registration in source pixels. Keep feet planted while attacks extend past the torso.
const bounds=[
 [10,0,302,310],[325,0,605,310],[645,0,921,310],[960,0,1245,310],
 [16,311,306,622],[316,311,610,622],[613,311,944,615],[948,311,1253,625],
 [15,627,310,931],[318,627,607,931],[640,617,910,929],[922,631,1253,929],
 [14,934,302,1253],[314,934,611,1253],[633,934,924,1253],[932,932,1253,1253]]
const anchors=[[162,308],[462,308],[776,305],[1090,305],[156,616],[455,616],[751,612],[1044,618],[155,930],[471,926],[757,904],[1065,925],[151,1246],[449,1243],[779,1244],[1092,1239]]
const hairLimit=[115,99,100,134,102,104,111,96,109,113,100,125,128,108,109,150]
const tints=['#55faff','#ffd23a','#ffe682','#fff397','#ff324d','#30eaff','#4076ff','#cd63ff']
function sprite(id,ss,n){
 let key=[id,ss,n].join()
 if(sprites.has(key))return sprites.get(key)
 const [x,y,r,b]=bounds[n],w=r-x,h=b-y,im=art[(id?'vegeta':'gohan')+(ss?'-ss':'')]
 const img=document.createElement('canvas');img.width=w;img.height=h
 const ctx=img.getContext('2d');ctx.drawImage(im,x,y,w,h,0,0,w,h)
 if(id&&ss>=4){
  const pixels=ctx.getImageData(0,0,w,hairLimit[n]),d=pixels.data
  let hue=[[255,22,47],[0,209,255],[29,74,245],[172,42,240]][ss-4]
  for(let i=0;i<d.length;i+=4){
   let R=d[i],G=d[i+1],B=d[i+2]
   if(R>60&&G>B*1.32&&G-B>22&&G>R*.49){
    let v=(R*.4+G*.6)/255,k=Math.min(1,v*1.45),a=Math.max(0,(v-.72)*3)
    for(let j=0;j<3;j++)d[i+j]=hue[j]*k*(1-a)+255*a
   }
  }
  ctx.putImageData(pixels,0,0)
 }
 sprites.set(key,img);return img
}
function stage(){
 c.drawImage(art.harbor,-4,-2,520,293)
 box(0,0,512,288,grad(0,288,'#15102e55','#35143605','#21143222'))
 for(let i=0;i<30;i++){
 let x=(i*147+t*.23)%535-12,y=70+(i*59)%137+6*Math.sin(t*.045+i)
 ellipse(x,y,1.5,.65,i%3?'#ffdb88':'#ffabcb')
 }
 tiles.forEach((v,i)=>{
 let x=i*32+16
 ellipse(x,235,16,5,'#25163265')
 for(let j of [-1,1]){
 line(x,235,x+j*9,232,1.5,ink);line(x+j*9,232,x+j*5,229,1,ink);line(x+j*5,229,x+j*16,225,1,ink)
 line(x,234,x+j*12,242,1,ink);line(x+j*12,242,x+j*19,243,1,ink)}
 if(v===2){
 poly('#271a2b',x-17,235,x-10,229,x+7,228,x+17,233,x+8,240,x-7,241)
 for(let j=0;j<8;j++){let u=x+Math.sin(j*4)*13,y=234+Math.cos(j*4)*5;poly('#98594c',u-4,y,u+3,y-1,u+1,y+3);poly('#e2a677',u-4,y,u+1,y-3,u+3,y-1)}
 }
 })
}
function pose(p){
 let {a,n,y}=p,m=moves[a]
 if(m){
 let d=n-m[0]
 if(d<0)return a==='pursuit'?11:a==='slam'?12:a==='launch'?3:a==='three'?10:4
 if(d<7)return {pursuit:7,jab:5,two:6,three:7,heavy:6,launch:12,counter:6,slam:15}[a]
 if(d<12)return a==='slam'?15:5
 return a==='counter'?1:0
 }
 if(y&&free(p))return 10
 return ({walk:[2,1,0,1][Math.floor(n/6)%4],low:3,guard:8,hurt:n<12?9:3,stun:9,wind:n<12?3:14,cast:13,charge:4,evade:n<5?3:n<14?11:1,dash:p.dir===p.f?11:8,feint:n<7?4:3,wrist:8})[a]??(n%104>79?0:1)
}
function aura(p,col,amp){
 c.save();c.globalCompositeOperation='lighter'
 glow(0,-61,77*amp,col+'5a')
 for(let i=0;i<24;i++){
 let v=(t*2+i*37)%125,x=(i%2?1:-1)*(29+12*Math.sin(t*.07+i))*amp
 poly(col+'55',x,-v,x*1.22,-v-11,x*.8,-v-34,x*.97,-v-14,x*.74,-v-5)
 }
 if(p.ss===(p.id?3:2)||p.ss>5)for(let j of [-1,1]){
 let h=(Math.floor(t/4)*17+50*j+100)%108,x=j*40
 for(let i=0;i<4;i++){let u=x+Math.sin(i*4+h)*13;line(x,-h,u,-h-10,1.1,ice);x=u;h+=10}
 }
 c.restore()
}
function figure(p,n=pose(p),factor=1){
 let {id,ss,rag}=p,col=tints[ss],s=(id?.437:.397)*factor*(ss?1.025:1)
 let [x,y]=bounds[n],[u,v]=anchors[n],img=sprite(id,ss,n)
 c.save();c.scale(p.f,1)
 if(ss||p.a==='wind')aura(p,ss?col:gold,factor)
 c.save();c.scale(s*(id&&ss===2?1.11:1),s)
 let dx=x-u,dy=y-v+(id?5:0)
 c.drawImage(img,dx,dy)
 if(rag){
 let [a,b]=[[0,-147],[1,-142],[0,-147],[9,-128],[0,-146],[0,-145],[20,-129],[13,-148],[0,-130],[0,-133],[-5,-135],[20,-124],[-7,-133],[0,-141],[1,-147],[5,-127]][n]
 for(let j=0;j<rag*2;j++){
 let X=a-23+(j%2)*20,Y=b+j*9
 poly('#29172d',X,Y,X+22,Y-12,X+8,Y,X+16,Y-1,X-2,Y+7)
 line(X+2,Y+1,X+12,Y-5,3,'#eb9968')
 }
 }
 c.restore()
 if(p.a==='charge')bolt(-23,-61,p.n>=(ss>=5?10:ss>=3?17:30)?16:8)
 if(p.a==='guard'){c.strokeStyle=p.parry>0?white:'#81efffb0';c.lineWidth=1.7;c.beginPath();c.ellipse(18,-69,22,42,0,-1.45,1.45);c.stroke()}
 c.restore()
}
function draw(p){
 let x=p.x,y=floor-p.y,frame=pose(p)
 ellipse(x,floor,43-p.y*.13,6,'#29132782');ellipse(x,floor,30,3,'#2d162e88')
 c.save();c.translate(x,y+(p.a==='idle'?Math.round(Math.sin(t*.095)*1.4):0))
 if(['dash','evade'].includes(p.a)){c.save();c.translate(-15*p.dir,0);c.globalAlpha=.25;figure(p,frame);c.restore()}
 figure(p,frame);c.restore()
}
function bolt(x,y,r){
 glow(x,y,r*2.4,'#30bcff');ellipse(x,y,r,r*.88,'#1389eb');ellipse(x,y,r*.85,r*.77,ice);ellipse(x,y,r*.68,r*.6,white)
}
function portrait(p,x,y,w,h,n=1){
 let im=sprite(p.id,p.ss,n)
 c.save();c.beginPath();c.rect(x,y,w,h);c.clip()
 c.drawImage(im,n===14?66:54,n===14?12:3,167,143,x,y,w,h)
 c.restore()
}
function hud(){
 for(let i=0;i<2;i++){
 let p=P[i],col=i?'#ff643a':'#00d8ff'
 c.save();if(i){c.translate(512,0);c.scale(-1,1)}
 poly(ink,5,5,239,5,226,33,190,33,184,40,50,40,44,46,5,46)
 poly(col,6,6,237,6,225,32,53,32,46,45,6,45)
 poly('#141021',7,7,235,7,224,31,49,31,45,44,7,44)
 box(8,8,39,35,grad(8,35,col,ink));portrait(p,8,8,39,35)
 box(49,19,174,10,'#641b35')
 box(49,19,174*p.hp/100,10,grad(19,10,'#fffac9',p.hp>25?'#ffca32':'#ff6851',p.hp>25?'#f18713':'#db223f'))
 for(let j=1;j<20;j++)box(49+8.7*j,19,.55,10,'#2e142b50')
 box(53,33,128,5,'#302447');box(53,33,p.m*1.28,5,grad(33,5,white,p.m===100?gold:col))
 c.restore()
 let align=i?'right':'left'
 label(names[p.id],i?462:50,16,10.5,white,align)
 label(forms[p.id].path[p.ss],i?288:224,16,7.7,gold,i?'left':'right')
 label(p.m>=100?'MAX':Math.floor(p.m)+'%',i?326:186,40,8,white,align)
 }
 poly(ink,232,21,256,1,280,21,256,43)
 poly(gold,234,21,256,3,278,21,256,41)
 poly(ink,236,21,256,5,276,21,256,39)
 label(practice?'LAB':'VS',256,26,13)
}
function select(){
 box(0,0,512,288,'#0b092973')
 for(let i=0;i<2;i++){
 let p=fighter(i,0,i?-1:1),col=i?'#ff6237':'#11cefa',x=i?374:138
 c.save()
 if(i){c.translate(512,0);c.scale(-1,1)}
 c.beginPath();c.moveTo(0,0);c.lineTo(212,0);c.lineTo(68,250);c.lineTo(0,250);c.closePath();c.clip()
 box(0,0,223,250,grad(0,250,ink,col,ink))
 c.globalAlpha=.5;portrait(p,-89,31,311,267)
 c.restore()
 glow(x,197,105,col+'87')
 ellipse(x,225,74,8,'#130a23a8')
 c.save();c.translate(x,226);figure(p,i?1:0,1.31);c.restore()
 poly(ink,x-107,224,x+107,224,x+95,260,x-119,260)
 poly(i===pick?gold:col,x-107,224,x+107,224,x+105,227,x-109,227)
 label(names[i],x,246,19,white)
 label(i?'ENERGY   /   PRESSURE':'SPEED   /   COUNTER',x,256,8,col)
 let u=i?449:63
 box(u-15,194,30,16,i===pick?gold:ink);label(i===pick?'P1':'CPU',u,206,11,i===pick?white:col)
 }
 box(0,0,512,41,grad(0,41,'#08091b','#10112cee'))
 label('FIGHTER SELECT',256,28,23,white)
 label('01   /   DUEL',16,25,9,gold,'left')
 label('SUNSET OVERPASS',496,25,9,gold,'right')
 label('VS',256,166,33,gold)
 box(0,261,512,27,ink);label('◀   SWITCH   ▶          ×   /   ENTER     FIGHT          △   /   P     PRACTICE',256,278,10)
}
function cinemaArt(){
 let {p,n,type}=film,rev=type==='reverse',col=rev?ice:tints[p.ss]||gold
 box(0,0,512,288,'#0b0626cd')
 glow(256,154,203,col+'bc')
 for(let i=0;i<72;i++){
 let a=i*2.4,r=76+(n*6+i*17)%145,u=Math.cos(a),v=Math.sin(a)
 poly(i%3?col+'6b':'#ffffff90',256+r*u,146+r*v,256+350*u,146+350*v,250+350*u,154+350*v)
 }
 c.save();c.translate(256,243);figure(p,rev?(n<35?4:6):14,n<35?1.24+n*.006:1.51);c.restore()
 box(0,246,512,42,'#0c0b20f2')
 label(n<35?(rev?'READ THE STRIKE':'POWER RISING'):rev?'TURNABOUT':forms[p.id].path[p.ss],256,275,22,col)
 if(n===35)box(0,0,512,288,white)
}
function sparks(){
 for(let o of fx){
 let x=o.x,y=o.y-(o.color==='#fff4a8'?24:0)
 line(x,y,x-o.u*1.7,y-o.v*1.7,o.l>8?1.45:.65,o.color)
 }
 if(!freeze||!fx.length)return
 let o=fx.at(-1),x=o.x,y=o.y-24
 if(o.color!=='#fff4a8'&&o.color!=='#65ffff')return
 if(freeze<=3&&fx.length<10){glow(x,y,16,'#ffbb42');return}
 let col=o.color==='#65ffff'?ice:'#ff7916'
 glow(x,y,39,col+'ef')
 for(let j=0;j<20;j++){
 let a=j*2.4,r=14+(j*19%37),u=Math.cos(a),v=Math.sin(a)
 poly(j%2?white:col,x-v*5,y+u*5,x+r*u,y+r*v,x+v*5,y-u*5)
 }
 ellipse(x,y,9,9,white)
}
function render(){
 c.setTransform(2,0,0,2,0,0);c.imageSmoothingEnabled=true;c.imageSmoothingQuality='low'
 c.save();if(shake&&mode==='fight')c.translate(Math.round(Math.sin(t*7)*shake*.34),0)
 stage()
 if(mode==='menu')select()
 else{
 if(film)cinemaArt()
 else{
 P.slice().sort((a,b)=>Number(!!moves[a.a])-Number(!!moves[b.a])).forEach(draw)
 for(let s of shots){let r=s.big?16:8;line(s.x,s.y-15,s.x-s.f*32,s.y-15,5,'#69dcff');bolt(s.x,s.y-15,r)}
 sparks()
 for(let p of P){
 let y=Math.max(57,88-p.y)
 if(p.a==='wind')label('INTERRUPT',p.x,y,10,gold)
 else if(p.ttl>0)label(p.msg,Math.max(65,Math.min(447,p.x)),y,11,white)
 }
 }
 hud()
 if(practice&&!film)label('P   /   EXIT PRACTICE',256,277,10)
 if(mode==='end'||paused){box(0,88,512,96,'#131129ef');label(paused?'PAUSED':names[P[0].hp?P[0].id:P[1].id]+' WINS',256,133,27,gold);label(paused?'RETURN TO WINDOW':'×  REMATCH      /      SHARE  SELECT',256,159,11)}
 }
 c.restore()
}
let last=performance.now(),acc=0
function frame(now){requestAnimationFrame(frame);acc+=Math.min(90,now-last);last=now;while(acc>=1000/60){tick();acc-=1000/60}render()}
const ready=loadArt().then(()=>{render();last=performance.now();requestAnimationFrame(frame)})

function line(x,y,u,v,width,color){
 c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.moveTo(x,y);c.lineTo(u,v);c.stroke()
}
