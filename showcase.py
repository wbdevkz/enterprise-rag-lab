"""Generate a self-contained showcase from fictional examples and recorded outputs only."""
from pathlib import Path
import json
from server import DEMO

page = Path('index.html').read_text()
page = page.replace('Enterprise AI &nbsp; / &nbsp; Local workspace','Enterprise AI &nbsp; / &nbsp; Interactive preview').replace('PDF, TXT or MD','TXT or MD').replace('.txt,.md,.pdf','.txt,.md').replace('Uploaded documents persist until removed.', 'Files stay in this tab. Reload to reset.').replace('Hybrid retrieval','Keyword preview').replace('Inspect every source and check the evidence behind each answer.', 'Try three recorded Qwen3 answers or search your own text in this tab.').replace('AI draft · verify before use','Recorded Qwen3 draft · verify before use').replace('Sources only · MLX disabled','Preview · local text matches').replace('Retrieving evidence and checking citations…','Searching this tab…')
start=page.index('async function api')
end=page.index('function draw')
page=page[:start]+('const sample='+json.dumps(DEMO)+'\n')+r"""
const recordings=[
 ['What should I check before a payment retry?', 'Check the provider settlement status before a retry.'],
 ['How long does temporary admin access last?', 'Temporary admin access lasts for 30 minutes.'],
 ['How are duplicate Kafka events handled?', 'Duplicate Kafka events with the same event ID and payload are ignored.']
]
let library=[],seq=0
function add(name,text){
 if(library.some(d=>d.text===text))return false
 library.push({id:String(++seq),name,text,count:1});return true
}
async function api(path,body,name){
 let duplicate=false
 if(path==='demo')Object.entries(sample).forEach(([n,t])=>add(n,t))
 if(path==='remove')library=library.filter(d=>d.id!==JSON.parse(body).id)
 if(path==='upload'){
  if(!/\.(txt|md)$/i.test(name))throw Error('Use TXT or MD in this preview.')
  duplicate=!add(name,await body.text())
 }
 if(path==='ask'){
  const q=JSON.parse(body).q.trim(),i=recordings.findIndex(a=>a[0]===q)
  const terms=[...new Set(q.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu)||[])].filter(t=>!['the','are','can','what','how','does','should','for'].includes(t))
  const sources=library.map(d=>{
    let text=d.text.toLowerCase(),offset=Math.max(0,Math.min(...terms.map(t=>text.indexOf(t)).filter(n=>n>=0),text.length)-80)
    return {...d,text:d.text.slice(offset,offset+800),page:1,chunk:1,score:terms.filter(t=>text.includes(t)).length}
  }).filter(d=>d.score).sort((a,b)=>b.score-a.score).slice(0,3)
  const pos=i<0?-1:sources.findIndex(d=>d.text===Object.values(sample)[i])
  return {sources,mode:pos>=0?'draft':sources.length?'evidence':'empty',answer:pos>=0?recordings[i][1]:'',citations:pos>=0?[pos+1]:[],ms:0}
 }
 return {docs:library,storage:'In memory',model:'Preview',duplicate}
}
"""+page[end:]
page=page.replace("+' sources · '+a.ms+' ms'","+' sources'").replace('Page \'+s.page+\' · Chunk \'+s.chunk+\' · Rank score ', 'Matching terms ')
Path('docs').mkdir(exist_ok=True)
Path('docs/index.html').write_text(page)
