const ink='#0f0d12',white='#f3ebd8',gold='#d9a441',ice='#75e8e0',red='#d94343',steel='#6c6662'
function box(x,y,w,h,col){c.fillStyle=col;c.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h))}
function poly(col,...v){
 c.fillStyle=col;c.beginPath();for(let i=0;i<v.length;i+=2)c.lineTo(Math.round(v[i]),Math.round(v[i+1]));c.closePath();c.fill()
}
const art={},sprites=new Map()
let scanPat=null
function label(s,x,y,size=10,col=white,align='center',slant=true){
 c.save();c.textAlign=align;c.font=(slant?'italic ':'')+'900 '+size+'px Impact, "Arial Black", Arial, sans-serif';c.lineJoin='round';c.lineWidth=Math.max(2,size*.2);c.strokeStyle='#09080c';c.strokeText(s,x,y);c.fillStyle=col;c.fillText(s,x,y);c.restore()
}
function grad(y,h,...colors){let g=c.createLinearGradient(0,y,0,y+h);colors.forEach((a,i)=>g.addColorStop(i/(colors.length-1),a));return g}
function glow(x,y,r,color){
 let g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)
}
function ellipse(x,y,w,h,color){c.fillStyle=color;c.beginPath();c.ellipse(x,y,w,h,0,0,7);c.fill()}
async function loadArt(){
 await Promise.all(['gohan','vegeta','wasteland','harbor','gohan-ss','vegeta-ss','logo'].map(async name=>{
  let im=art[name]=new Image();im.src=name==='vegeta-ss'?paletteSource:'assets/'+name+'.png';await im.decode()
 }))
 const sc=document.createElement('canvas');sc.width=2;sc.height=4
 const sctx=sc.getContext('2d');sctx.fillStyle='rgba(0,0,0,0.14)';sctx.fillRect(0,0,2,1);sctx.fillStyle='rgba(255,238,200,0.025)';sctx.fillRect(0,2,2,1)
 scanPat=c.createPattern(sc,'repeat')
 syncStageUi()
 document.getElementById?.('splash')?.classList.add('done')
}
// Exact measured cell registration in source pixels (1024x1024 4x4 sheets). Feet stay locked to ground.
const spriteMetrics=[
 {
  bounds:[[48,30,207,252],[308,24,453,253],[584,11,696,253],[821,52,956,252],[38,286,202,507],[286,284,488,507],[536,287,752,504],[796,272,1001,507],[48,539,201,765],[309,531,466,766],[570,519,709,756],[804,560,979,758],[69,778,191,1019],[296,795,450,1020],[561,790,715,1019],[818,791,966,1020]],
  anchors:[[128,249],[380,250],[634,250],[894,249],[123,504],[380,504],[641,501],[883,504],[125,762],[382,763],[641,753],[894,755],[129,1016],[378,1017],[638,1016],[892,1017]],
  hairLimit:[86,89,94,78,86,87,84,92,88,92,92,77,94,88,89,89],
  scale:.505,
  face:[28,10,94,78]
 },
 {
  bounds:[[45,25,210,253],[308,16,457,253],[574,11,708,253],[831,54,960,247],[44,280,201,509],[290,276,489,509],[533,284,754,505],[792,269,1007,508],[53,533,197,766],[297,545,480,766],[570,519,704,760],[805,552,992,760],[58,779,191,1021],[296,789,467,1020],[565,782,718,1020],[821,788,965,1020]],
  anchors:[[124,250],[382,250],[634,250],[896,244],[127,506],[374,506],[638,502],[882,505],[127,763],[382,763],[638,757],[900,757],[127,1018],[382,1017],[638,1017],[893,1017]],
  hairLimit:[72,74,76,62,72,74,70,75,74,70,76,66,76,72,75,73],
  scale:.545,
  face:[32,12,92,78]
 }
]
const tints=['#6bd8df','#e6b83a','#f0cf65','#f7e37e','#d93045','#2ecce8','#3a6be8','#9e42d9']
function sprite(id,ss,n){
 let key=[id,ss,n].join()
 if(sprites.has(key))return sprites.get(key)
 const meta=spriteMetrics[id], [x,y,r,b]=meta.bounds[n],w=r-x,h=b-y,im=art[(id?'vegeta':'gohan')+(ss?'-ss':'')]
 const img=document.createElement('canvas');img.width=w;img.height=h
 const ctx=img.getContext('2d');ctx.imageSmoothingEnabled=false;ctx.drawImage(im,x,y,w,h,0,0,w,h)
 if(id&&ss>=4){
  const lim=Math.min(h,meta.hairLimit[n]),topBand=Math.floor(lim*.64)
  const pixels=ctx.getImageData(0,0,w,lim),d=pixels.data
  let hue=[[216,28,44],[26,196,232],[36,78,225],[152,44,218]][ss-4]
  for(let i=0;i<d.length;i+=4){
   if(d[i+3]<=40)continue
   let R=d[i],G=d[i+1],B=d[i+2],py=(i>>2)/w
   let isHair=py<topBand
    ?(R>95&&G>60&&R-B>36&&G-B>20&&(G-B)>(R-G)*.45)
    :(R>110&&G>85&&(G-B)>40&&(G-B)>(R-G)*1.15)
   if(isHair){
    let v=(R*.42+G*.58)/255,k=Math.min(1,v*1.32),a=Math.max(0,(v-.80)*2.4)
    for(let j=0;j<3;j++)d[i+j]=hue[j]*k*(1-a)+255*a
   }
  }
  ctx.putImageData(pixels,0,0)
 }
 sprites.set(key,img);return img
}
function stage(){
 const st=stages[stageId]?.id||'wasteland'
 c.imageSmoothingEnabled=false
 c.drawImage(art[st],-2,-1,516,290)
 if(st==='wasteland'){
  // Muted vintage cel-TV atmosphere & drifting canyon dust
  box(0,0,512,288,grad(0,288,'#14101644','#281a1008','#120d0c30'))
  for(let i=0;i<24;i++){
   let x=(i*139+t*.32)%530-10,y=96+(i*53)%135+4*Math.sin(t*.04+i)
   box(x,y,i%4?1.5:2.5,1,i%3?'#d8b88c66':'#9e7b5a55')
  }
 }else{
  // Toned-down Sunset Overpass for gritty consistency
  box(0,0,512,288,grad(0,288,'#120e1e66','#2a16221c','#140d1844'))
  for(let i=0;i<24;i++){
   let x=(i*147+t*.23)%535-12,y=70+(i*59)%137+6*Math.sin(t*.045+i)
   ellipse(x,y,1.3,.6,i%3?'#e3be7a88':'#cf8ca077')
  }
 }
 tiles.forEach((v,i)=>{
  let x=i*32+16
  ellipse(x,235,17,5,'#1b121478')
  for(let j of [-1,1]){
   line(x,235,x+j*9,232,1.5,ink);line(x+j*9,232,x+j*5,229,1,ink);line(x+j*5,229,x+j*16,225,1,ink)
   line(x,234,x+j*12,242,1,ink);line(x+j*12,242,x+j*19,243,1,ink)
  }
  if(v===2){
   poly('#1b1416',x-18,235,x-10,229,x+8,228,x+18,233,x+9,240,x-8,241)
   for(let j=0;j<8;j++){
    let u=x+Math.sin(j*4)*13,y=234+Math.cos(j*4)*5
    poly(st==='wasteland'?'#6e5543':'#784c45',u-4,y,u+3,y-1,u+1,y+3)
    poly(st==='wasteland'?'#b59373':'#c4916b',u-4,y,u+1,y-3,u+3,y-1)
   }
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
 glow(0,-62,72*amp,col+'48')
 for(let i=0;i<20;i++){
  let v=(t*2.2+i*37)%122,x=(i%2?1:-1)*(26+10*Math.sin(t*.07+i))*amp
  poly(col+'4a',x,-v,x*1.2,-v-11,x*.78,-v-34,x*.95,-v-14,x*.72,-v-5)
 }
 if(p.ss===(p.id?3:2)||p.ss>5)for(let j of [-1,1]){
  let h=(Math.floor(t/4)*17+50*j+100)%108,x=j*36
  for(let i=0;i<4;i++){let u=x+Math.sin(i*4+h)*12;line(x,-h,u,-h-10,1.15,ice);x=u;h+=10}
 }
 c.restore()
}
function figure(p,n=pose(p),factor=1){
 let {id,ss}=p,col=tints[ss],meta=spriteMetrics[id]
 let s=meta.scale*factor*(ss?1.02:1)
 let [x,y]=meta.bounds[n],[u,v]=meta.anchors[n],img=sprite(id,ss,n)
 c.save();c.scale(p.f,1)
 if(ss||p.a==='wind')aura(p,ss?col:gold,factor)
 c.save();c.scale(s*(id&&ss===2?1.09:1),s)
 c.imageSmoothingEnabled=false
 let dx=x-u,dy=y-v
 c.drawImage(img,dx,dy)
 c.restore()
 if(p.a==='charge')bolt(-23,-61,p.n>=(ss>=5?10:ss>=3?17:30)?16:8)
 if(p.a==='guard'){c.strokeStyle=p.parry>0?white:'#88d8e6a8';c.lineWidth=1.6;c.beginPath();c.ellipse(18,-66,21,40,0,-1.45,1.45);c.stroke()}
 c.restore()
}
function draw(p){
 let x=p.x,y=floor-p.y,frame=pose(p)
 ellipse(x,floor,38-p.y*.12,5.5,'#140d0e99');ellipse(x,floor,25,2.6,'#0d080a99')
 c.save();c.translate(x,y+(p.a==='idle'?Math.round(Math.sin(t*.095)*1.2):0))
 if(['dash','evade'].includes(p.a)){c.save();c.translate(-14*p.dir,0);c.globalAlpha=.26;figure(p,frame);c.restore()}
 figure(p,frame);c.restore()
}
function bolt(x,y,r){
 glow(x,y,r*2.2,'#2ca8e8');ellipse(x,y,r,r*.88,'#1577cc');ellipse(x,y,r*.82,r*.74,ice);ellipse(x,y,r*.62,r*.55,white)
}
function portrait(p,x,y,w,h,n=1){
 let im=sprite(p.id,p.ss,n),[fx,fy,fw,fh]=spriteMetrics[p.id].face
 c.save();c.beginPath();c.rect(x,y,w,h);c.clip()
 c.imageSmoothingEnabled=false
 c.drawImage(im,fx,fy,fw,fh,x,y,w,h)
 c.restore()
}
function drawLogo(cx,cy,maxW){
 if(!art.logo)return
 const ratio=art.logo.height/art.logo.width,w=maxW,h=w*ratio
 c.save();c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high'
 c.shadowColor='rgba(0,0,0,0.88)';c.shadowBlur=10;c.shadowOffsetY=3
 c.drawImage(art.logo,Math.round(cx-w/2),Math.round(cy-h/2),Math.round(w),Math.round(h))
 c.restore()
}
function hud(){
 for(let i=0;i<2;i++){
  let p=P[i],accent=i?'#c94932':'#3fa3bd'
  c.save();if(i){c.translate(512,0);c.scale(-1,1)}
  // Heavy gunmetal arcade frame
  poly('#09080c',4,5,237,5,224,33,189,33,183,41,49,41,43,47,4,47)
  poly('#57504b',5,6,235,6,223,32,52,32,45,46,5,46)
  poly('#151317',7,8,233,8,222,31,49,31,44,44,7,44)
  // Accent metallic stripe
  box(49,17,174,1.5,accent)
  // Portrait frame
  box(8,8,37,35,grad(8,35,'#2b2528','#0d0b0f'));portrait(p,8,8,37,35)
  c.strokeStyle='#7a7066';c.lineWidth=1;c.strokeRect(8.5,8.5,36,34)
  // Health bar backing + crimson damage trail + vintage gold/red fill
  box(49,20,173,10,'#261116')
  if(p.trail>p.hp)box(49,20,173*p.trail/100,10,'#9e2026')
  box(49,20,173*p.hp/100,10,grad(20,10,'#f5e4a6',p.hp>25?'#d99b26':'#e04a3a',p.hp>25?'#9e5a14':'#8f181f'))
  for(let j=1;j<10;j++)box(49+17.3*j,20,.6,10,'#0c0a0e66')
  // 3-Segment Ki / Super gauge
  box(52,33,128,5.5,'#1e1a22')
  const mCol=p.m>=100?(t%16<8?'#fff1b8':gold):accent
  box(52,33,p.m*1.28,5.5,grad(33,5.5,white,mCol,'#2a3545'))
  box(52+42.6,33,1,5.5,'#09080c');box(52+85.3,33,1,5.5,'#09080c')
  c.restore()
  let align=i?'right':'left'
  label(names[p.id],i?463:50,15.5,9.8,white,align)
  label(forms[p.id].path[p.ss],i?289:222,15.5,7.3,gold,i?'left':'right')
  label(p.m>=100?'MAX':Math.floor(p.m)+'%',i?328:184,40.5,7.6,p.m>=100?gold:'#cbbba0',align)
  // Hyper DBZ style RUSH combo counter
  if(p.combo>=2&&p.comboTtl>0){
   const cx=i?456:56,pulse=p.comboTtl>65?1.18:1
   c.save();c.translate(cx,74);c.scale(pulse,pulse)
   label(p.combo+' RUSH',0,0,18,gold,i?'right':'left')
   label(p.comboDmg+' DMG',0,12,8.5,'#e6d2ad',i?'right':'left')
   c.restore()
  }
 }
 // Forged steel center VS / LAB diamond
 poly('#09080c',233,21,256,2,279,21,256,42)
 poly('#786c5e',235,21,256,4,277,21,256,40)
 poly('#171419',237,21,256,6,275,21,256,38)
 label(practice?'LAB':'VS',256,25.5,12,gold)
}
function select(){
 box(0,0,512,288,'#09070ba8')
 for(let i=0;i<2;i++){
  let p=fighter(i,0,i?-1:1),accent=i?'#c94932':'#3fa3bd',x=i?374:138
  c.save()
  if(i){c.translate(512,0);c.scale(-1,1)}
  c.beginPath();c.moveTo(0,0);c.lineTo(208,0);c.lineTo(66,258);c.lineTo(0,258);c.closePath();c.clip()
  box(0,0,218,258,grad(0,258,'#0c0a0f',accent+'55','#0c0a0f'))
  c.globalAlpha=.34;portrait(p,-34,42,235,205)
  c.restore()
  glow(x,200,92,accent+'44')
  ellipse(x,226,68,7,'#090609cc')
  c.save();c.translate(x,226);figure(p,i?1:0,1.22);c.restore()
  // Heavy metallic nameplate
  poly('#09080c',x-106,225,x+106,225,x+94,259,x-118,259)
  poly(i===pick?gold:'#57504b',x-106,225,x+106,225,x+104,228,x-108,228)
  label(names[i],x,246,17.5,white)
  label(i?'PRESSURE   /   KI BLAST':'SPEED   /   COUNTER',x,256,7.5,i===pick?gold:'#9faeb5')
  let u=i?452:60
  box(u-16,195,32,15,i===pick?gold:'#1c191f')
  c.strokeStyle=i===pick?'#fff2c4':'#57504b';c.lineWidth=1;c.strokeRect(u-15.5,195.5,31,14)
  label(i===pick?'P1':'CPU',u,206.5,10,i===pick?'#141008':'#b8b0a4')
 }
 // Top forged chrome DBZ PAIN banner
 box(0,0,512,56,grad(0,56,'#07060a','#0d0b10cc','#0d0b1000'))
 drawLogo(256,33,132)
 label('01  /  ARCADE DUEL',14,20,8.2,gold,'left')
 label('STAGE: '+stages[stageId].name,498,20,8.2,gold,'right')
 label('VS',256,164,30,gold)
 box(0,262,512,26,'#09080cf0')
 box(0,262,512,1,'#473f38')
 label('◀ SWITCH ▶     × / ENTER  FIGHT     △ / P  PRACTICE     S / L1  STAGE',256,278,8.5,'#d9ceb6')
}
function cinemaArt(){
 let {p,n,type}=film,rev=type==='reverse',col=rev?ice:tints[p.ss]||gold
 box(0,0,512,288,'#08060ce0')
 glow(256,154,196,col+'99')
 for(let i=0;i<64;i++){
  let a=i*2.4,r=74+(n*6+i*17)%145,u=Math.cos(a),v=Math.sin(a)
  poly(i%3?col+'55':'#f5ebd677',256+r*u,146+r*v,256+350*u,146+350*v,250+350*u,154+350*v)
 }
 c.save();c.translate(256,242);figure(p,rev?(n<35?4:6):14,n<35?1.18+n*.005:1.42);c.restore()
 box(0,244,512,44,'#09080cf2')
 box(0,244,512,1.5,col)
 label(n<35?(rev?'READ THE STRIKE':'POWER RISING'):rev?'TURNABOUT':forms[p.id].path[p.ss],256,274,21,col)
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
 if(freeze<=3&&fx.length<10){glow(x,y,16,'#e8a838');return}
 let col=o.color==='#65ffff'?ice:'#e86818'
 glow(x,y,38,col+'df')
 for(let j=0;j<20;j++){
  let a=j*2.4,r=14+(j*19%37),u=Math.cos(a),v=Math.sin(a)
  poly(j%2?white:col,x-v*5,y+u*5,x+r*u,y+r*v,x+v*5,y-u*5)
 }
 ellipse(x,y,9,9,white)
}
function vintageOverlay(){
 // Subtle 90s DBZ cel-TV / Sega-era vintage color grade & edge vignette (low contrast glare)
 const vig=c.createRadialGradient(256,144,120,256,144,320)
 vig.addColorStop(0,'rgba(24,18,12,0.03)')
 vig.addColorStop(1,'rgba(6,5,9,0.28)')
 c.fillStyle=vig;c.fillRect(0,0,512,288)
 if(crt&&scanPat){
  c.save();c.fillStyle=scanPat;c.fillRect(0,0,512,288);c.restore()
 }
}
function render(){
 c.setTransform(2,0,0,2,0,0);c.imageSmoothingEnabled=false
 c.save();if(shake&&mode==='fight')c.translate(Math.round(Math.sin(t*7)*shake*.34),0)
 stage()
 if(mode==='menu')select()
 else{
  if(film)cinemaArt()
  else{
   P.slice().sort((a,b)=>Number(!!moves[a.a])-Number(!!moves[b.a])).forEach(draw)
   for(let s of shots){let r=s.big?16:8;line(s.x,s.y-15,s.x-s.f*32,s.y-15,5,'#5cc4e8');bolt(s.x,s.y-15,r)}
   sparks()
   for(let p of P){
    let y=Math.max(57,88-p.y)
    if(p.a==='wind')label('INTERRUPT',p.x,y,10,gold)
    else if(p.ttl>0)label(p.msg,Math.max(65,Math.min(447,p.x)),y,11,p.msg==='COUNTER!'?gold:white)
   }
  }
  hud()
  if(practice&&!film)label('P  /  EXIT PRACTICE',256,278,9,'#d9ceb6')
  if(mode==='end'||paused){
   box(0,84,512,108,'#09080cf0');box(0,84,512,1.5,gold);box(0,191,512,1.5,gold)
   label(paused?'PAUSED':names[P[0].hp?P[0].id:P[1].id]+' WINS',256,134,26,gold)
   label(paused?'RETURN TO WINDOW':'×  REMATCH     /     SHARE  SELECT',256,162,10.5,white)
  }
 }
 vintageOverlay()
 c.restore()
}
let last=performance.now(),acc=0
function frame(now){requestAnimationFrame(frame);acc+=Math.min(90,now-last);last=now;while(acc>=1000/60){tick();acc-=1000/60}render()}
const ready=loadArt().then(()=>{render();last=performance.now();requestAnimationFrame(frame)})

function line(x,y,u,v,width,color){
 c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.moveTo(x,y);c.lineTo(u,v);c.stroke()
}
