const {JSDOM}=require('jsdom'),assert=require('node:assert/strict')
const fs=require('node:fs')
async function test(preview){
 const url='http://127.0.0.1:8767/'
 const html=preview?fs.readFileSync('docs/index.html','utf8'):await (await fetch(url)).text()
 const dom=new JSDOM(html,{url,runScripts:'dangerously',beforeParse(w){
  w.fetch=(path,opts)=>fetch(url+path,opts)
 }})
 const doc=dom.window.document
 async function wait(fn){
  for(let i=0;i<500;i++){if(fn())return;await new Promise(r=>setTimeout(r,50))}
  throw Error(doc.querySelector('#result').textContent)
 }
 await wait(()=>doc.querySelector('#count').textContent)
 for(const [i,button] of [...doc.querySelectorAll('.samples button')].entries()){
  button.click()
  await wait(()=>!doc.querySelector('#ask').disabled && doc.querySelector('details[open]'))
  assert.match(doc.querySelector('details[open]').textContent,/cited/)
  assert.ok(doc.querySelector('details[open]').textContent.includes('0'+(i+1)))
 }
 doc.querySelector('#q').value='planetary biology'
 doc.querySelector('form').requestSubmit()
 await wait(()=>doc.querySelector('#result').textContent.includes('No supporting evidence'))
 dom.window.close()
 console.log(preview?'preview OK':'live OK')
}
test(true).then(()=>process.argv.includes('--live')&&test(false)).catch(e=>{console.error(e);process.exitCode=1})
