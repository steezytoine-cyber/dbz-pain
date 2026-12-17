// Run with node balance.cjs. Execute the game without graphics or audio.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const math=Object.create(Math)
vm.runInNewContext(fs.readFileSync(__dirname+'/fight.js','utf8')+'\n('+verify.toString()+')()',{
 Math:math,assert,console,document:{querySelector:()=>({getContext:()=>({})})},tips:{},pad:{},navigator:{}
})
function verify(){
 const ue=forms[1].path.indexOf('ULTRA EGO')
 function seedGame(seed){
  Math.random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  keys={};old={};pick=0;practice=false;start()
 }
 // Attack from normal range via control and active hit frames. Isolate one attack.
 for(const [g,v,expected] of [[0,0,[4,4,14,14]],[1,1,[4,4,14,14]],[2,3,[4,4,14,14]],[0,ue,[3,5,11,17]],[2,ue,[4,4,13,15]]]){
  const result=[]
  for(const move of ['jab','heavy'])for(const id of [0,1]){
   seedGame(21);P[0].ss=g;P[1].ss=v;P[0].x=220;P[1].x=266
   P[1].ai=999
   if(id===0)keys[move]=true
   else control(P[1],P[0],{['$'+move]:true})
   for(let j=0;j<20&&!P[id].hit;j++)tick()
   result.push(100-P[1-id].hp)
  }
  assert.deepEqual(result,expected)
  console.log('Gohan',g,'Vegeta',v,'jab G/V, heavy G/V',result)
 }
 seedGame(8)
 const [g,v]=P
 v.ss=ue;v.hp=1
 assert.equal(strikeDamage(v,g,14),17)
 assert.equal(strikeDamage(v,g,28),34)
 act(g,'guard');damage(v,g,'heavy',14);assert.equal(g.hp,100)
 g.parry=5;damage(v,g,'heavy',14);assert.equal(g.hp,100);assert(g.window>0)
 // Start the CPU at Ultra Ego using the normal starting slot. From here only keys change.
 for(const [delay,anticipate] of [[0,false],[6,false],[12,false],[6,true],[12,true]]){
 let wins=0
 for(let seed=1;seed<=10;seed++){
  forms[1].start=ue;seedGame(seed);forms[1].start=0
  const queue=Array.from({length:delay},()=>({}))
  let [p,q]=P,parries=0,slams=0,j=0
  for(;j<5400&&mode==='fight';j++){
   let prev=p.a
   const range=dist(p,q)
   keys={}
   if(p.window>0)keys.skill=true
   else if(p.a==='counter'&&p.hit)keys.heavy=true
   else if(q.a==='heavy'&&q.n>=12-(anticipate?delay:0)||q.a==='jab'||shots.some(s=>Math.abs(s.x-p.x)<50))keys.guard=true
   else if(range>52)keys[p.x<q.x?'right':'left']=true
   else if(q.a==='hurt'||q.a==='cast'||q.a==='charge'||q.a==='evade'&&q.n>=12)keys.jab=j%9===0
   else if(j%47===0)keys.heavy=true
   queue.push(keys);keys=queue.shift()
   let before=[p.hp,q.hp];tick()
   assert(p.hp<=before[0]&&q.hp<=before[1])
   if(prev!==p.a&&p.a==='counter')parries++
   if(prev!==p.a&&p.a==='slam')slams++
   assert.equal(p.ss,0);assert.equal(q.ss,ue)
  }
  if(q.hp===0&&p.hp>0&&mode==='end')wins++
  if(seed===3)console.log({seed,frames:j,gohan:p.hp,vegeta:q.hp,parries,slams})
 }
 if(delay===0)assert(wins>0)
 console.log('Earlier heavy read',anticipate,'Input delay',delay,'frames. Base wins',wins,'of 10')
 }
}
