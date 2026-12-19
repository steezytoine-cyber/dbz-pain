const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
try{
const page=await browser.newPage(),errors=[]
page.on('pageerror',e=>errors.push(e.message))
await page.goto(process.env.DBZ_PAIN_URL||process.env.BREAKFALL_URL||'file://'+process.cwd()+'/index.html')
await page.evaluate(()=>ready)
await page.keyboard.down('p');await page.waitForFunction(()=>practice);await page.keyboard.up('p')
await page.keyboard.down('ArrowRight');await page.waitForFunction(()=>P[0].x>170);await page.keyboard.up('ArrowRight')
await page.waitForFunction(()=>P[0].a==='idle')
console.log(await page.evaluate(()=>{
let checks=0
function ok(v,m){if(!v)throw Error(m);checks++}
const btn=Array.from({length:17},()=>({pressed:false})),axes=[0,0]
Object.defineProperty(navigator,'getGamepads',{value:()=>[{mapping:'standard',buttons:btn,axes}]})
function run(n,...ids){btn.forEach((b,i)=>b.pressed=ids.includes(i));while(n--){tick();render()}}
let p,q
function reset(x=200,r=60){start();[p,q]=P;p.x=x;q.x=x+r;run(1)}
for(let d of [14,15]){
 reset(200,170);run(1,d);run(1);let x=p.x;run(1,d);ok(p.a==='dash'&&(p.x-x)*(d===14?-1:1)>5,'dash')
 run(5,4);ok(p.a==='guard','guard cancel')
}
reset(31);run(10,14);ok(p.x===30,'corner')
reset(200,170);axes[0]=1;run(4,12);axes[0]=-1;run(8);ok(p.vx<0&&p.y>0,'steer');axes[0]=0;run(32);ok(!p.y&&!p.vx,'landing')
for(let launch of [true,false])for(let late of [false,true]){
 reset();run(launch?13:18,3,launch?13:-1);ok(p.chase>0,'confirm')
 if(late)run(6+p.chase-1)
 run(11,12);if(!late)run(6)
 ok(p.a==='pursuit'&&p.hit&&!p.chase,'one followup '+launch+' '+late)
 run(55);ok(!p.y&&!q.y,'settle')
}
reset();act(q,'guard',50);run(18,3);ok(!p.chase,'blocked')
reset();act(q,'launch',35);q.n=11;run(1);control(q,p,{$up:true});run(18,0)
ok(p.hp===91&&!q.hit&&!p.fall,'held escape')
return checks
}))
assert.deepEqual(errors,[])
}finally{await browser.close()}
})()
