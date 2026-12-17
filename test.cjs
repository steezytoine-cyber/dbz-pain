const {chromium}=require('playwright'),assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true})
try{
const page=await browser.newPage()
page.on('pageerror',e=>console.log('ERROR',e))
await page.goto('file://'+process.cwd()+'/index.html')
await page.evaluate(()=>ready);await page.waitForTimeout(300)
await page.screenshot({path:'Preview.png'})
await page.keyboard.down('Enter');await page.waitForTimeout(160);await page.keyboard.up('Enter')
assert.equal(await page.evaluate(()=>mode),'fight')
await page.screenshot({path:'Gameplay.png'})
console.log(await page.evaluate(()=>{
let log=[],check=(b,s)=>{if(!b)throw Error(s);log.push(s)}
let btn=Array.from({length:17},()=>({pressed:false})),axes=[0,0]
navigator.getGamepads=()=>[{mapping:'standard',buttons:btn,axes}]
function run(n,...ids){btn.forEach((b,i)=>b.pressed=ids.includes(i));while(n--)tick()}
let p,q
function reset(i=0){pick=i;start();[p,q]=P;q.ai=999;q.block=999;p.x=200;q.x=248;run(1)}
reset();run(1,2);check(p.a==='jab','square');reset();run(1,13,3);check(p.a==='launch','launcher')
reset();act(q,'heavy',39);q.n=16;run(1,4);check(p.window>0,'perfect');run(8,4);run(7,1);check(p.hit,'counter');run(6,3);check(p.a==='slam','slam')
reset();p.m=100;act(q,'heavy',39);run(1,4,5);check(film?.type==='reverse','reversal');run(88);check(q.hp===72,'reversal damage')
for(let i of [0,1]){
reset(i);p.rag=1
for(let j=1;j<forms[i].path.length;j++){p.m=100;run(1,5);run(40);check(!!film,'windup');run(89,4);check(p.ss===j&&p.rag===1&&p.a==='guard'&&dist(p,q)>160,'stage '+j+' guard')}
p.m=100;run(2,5);check(p.a!=='wind','cap')
}
reset(1);q.x=400;run(34,1);run(1);check(shots[0]?.big,'charged shot')
reset();p.m=100;run(1,5);act(q,'jab',16);q.n=4;run(1);check(p.a==='hurt'&&!film,'interrupt')
reset();axes[0]=-1;run(1);axes[0]=0;run(1);axes[0]=-1;run(1);check(p.a==='dash','stick dash');axes[0]=0
crack(p);crack(p);check(tiles[Math.floor(p.x/32)]===2,'break')
reset(1);q.x=433;run(2,1);run(1);check(shots.length===1&&!shots[0].big,'tap shot')
reset();run(1,12);check(p.y>0,'jump')
reset();run(1,13);check(p.a==='low','crouch')
reset();run(1,4,5);check(!film,'reversal denied')
reset();p.m=100;run(1,4,5);check(!film&&p.m===100,'no attack no spend')
for(let stage=0;stage<forms[0].path.length;stage++){
 for(let [button,pose] of [[2,'jab'],[3,'slam'],[0,'evade'],[-1,'guard'],[4,'guard']]){
  reset();p.ss=stage;q.ss=forms[1].path.indexOf('ULTRA EGO')
  act(q,'heavy',39);q.n=16;run(9,4);run(7,1,4)
  check(q.ss===7&&p.a==='counter'&&p.hit,'counter '+stage+' vs UE')
  while(freeze)run(1)
  while(p.a==='counter'&&p.n<34)run(1)
  check(p.a==='counter'&&p.n===34,'window preserved')
  run(button===4||button===-1?2:1,button);check(p.a===pose,pose+' at '+stage)
  if(button===-1){run(11);check(p.a==='guard','ready');run(1);check(p.a==='idle','neutral')}
  if(button===4){run(20,4);check(p.a==='guard','held guard');run(1);check(p.a==='idle','release')}
 }
}
reset(1);act(p,'counter',36);p.n=35;p.hit=true;run(1);check(p.a==='guard','default recovery for Vegeta')
reset();q.block=0;q.ai=999;run(1,2);run(11);run(1,2);run(11);run(1,2);check(p.a==='three','chain')
reset(1);q.block=0;p.ss=1;run(18,3);run(7);run(1,15);run(1);run(1,15);check(p.a==='dash','heavy cancel')
reset(1);q.x=450;for(let j=1;j<=7;j++){q.block=999;q.ai=999;run(265);run(1,5);run(128);check(p.ss===j,'earned '+j)}
reset();q.block=0;q.hp=1;run(7,2);check(mode==='end','KO');run(1,0);check(mode==='fight'&&P[0].hp===100,'rematch')
forms[1].start=2;reset(1);check(p.ss===2,"starting slot");forms[1].start=0;return log
}))
}finally{await browser.close()}
})()
