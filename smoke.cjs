const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
try{
 const page=await browser.newPage(),errors=[]
 page.on('pageerror',err=>{errors.push(err.message);console.error(err)})
 await page.goto('file://'+process.cwd()+'/index.html')
 await page.bringToFront();await page.evaluate(()=>ready);await page.waitForFunction(()=>t>8)
 const state=()=>page.evaluate(()=>[t,beat,mode,...P.map(p=>[p.a,p.hp,p.ss])])
 async function hold(key,ms){
 let before=await state()
 await page.keyboard.down(key);await page.waitForTimeout(ms);await page.keyboard.up(key)
 let after=await state();console.log(key,after);assert(after[0]>before[0]);assert.deepEqual(errors,[])
 }
 await hold('Enter',400);assert.equal((await state())[2],'fight');await hold('ArrowRight',650)
 for(let key of ['j','i','u','ArrowUp','k','l','r','p'])await hold(key,410)
 await page.evaluate(()=>{window.buttons=Array.from({length:17},()=>({pressed:false}));Object.defineProperty(navigator,'getGamepads',{value:()=>[{mapping:'standard',buttons,axes:[0,0]}]})})
 for(let b of [5,4,15,2,3]){
 await page.evaluate(b=>buttons[b].pressed=true,b)
 await hold('Shift',b===5?3000:640)
 await page.evaluate(b=>buttons[b].pressed=false,b)
 }
 assert.equal((await state())[3][2],1)
 await hold('r',400);assert.equal((await state())[3][2],0)
}finally{await browser.close()}
})()
