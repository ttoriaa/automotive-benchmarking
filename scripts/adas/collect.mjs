import fs from 'node:fs'
const ids={20041:7793,25557:8183,10178:7727,9778:7777,5461:6492,25621:8224,4363:5769,25651:8251,10136:7684,10162:7704,10177:7728,10180:7730,25072:7929,25079:7936,25718:8273,25816:8431,25819:8429,25994:8171,3503:5262,4980:6072,5308:6354,5805:6637,5832:6654,6116:6906,8835:6913,8966:7174,9118:7305,9345:7395,9440:7413,9833:7687}
const names='3503 AION LX|4363 特斯拉 Model Y|4980 飞凡R7|5308 阿维塔11|5461 小鹏G9|5805 奔驰EQS SUV|5832 Polestar 4|6116 远航H9|8835 红旗天工08|8966 星纪元 ET|9118 智己LS6|9345 昊铂HT|9440 奥迪Q6L e-tron|9778 极氪7X|9833 乐道L60|10136 smart精灵#5|10162 红旗天工06|10177 岚图知音|10178 理想i8|10180 智界R7|20041 小米YU7|25072 昊铂HL|25079 奥迪Q6L Sportback e-tron|25557 理想i6|25621 小鹏GX|25651 特斯拉 Model Y L|25718 零跑D19|25816 星途EX7|25819 与众08|25994 钛7'.split('|')
let rows=fs.existsSync('data.json')?JSON.parse(fs.readFileSync('data.json')):[]
const get=async u=>{let r=await fetch('https://car.autohome.com.cn/'+u,{signal:AbortSignal.timeout(13000)});if(!r.ok)throw Error(r.status);let b=await r.arrayBuffer(),s=new TextDecoder().decode(b);return s.includes('�')?new TextDecoder('gbk').decode(b):s}
for(let line of names){
let d=line.split(' ')[0],n=line.slice(d.length+1),a=ids[d]
if(process.argv.length>2&&!process.argv.slice(2).includes(d))continue
try{
let t=await get('config/series/'+a+'.html'),p=await get('price/series-'+a+'.html')
let parse=k=>JSON.parse(t.split('var '+k+' = ')[1].split('\n')[0].trim().replace(/;$/,'')).result
let b=parse('config').paramtypeitems.flatMap(g=>g.paramitems),o=parse('option').configtypeitems.flatMap(g=>g.configitems)
let map=Object.fromEntries([...p.matchAll(/id="p(\d+)"><a[^>]*>([^<]+)/g)].map(m=>m.slice(1)))
for(let {specid:id} of b[0].valueitems)if(!map[id]){
await new Promise(r=>setTimeout(r,400))
try{map[id]=(await get('config/spec/'+id+'.html')).match(/<title>.*?(20\d\d款.*?)参数配置表/)?.[1]}catch{}
}
let list=b[0].valueitems.map(({specid:id})=>{
let item=i=>i?.valueitems.find(v=>v.specid==id)
let val=k=>{let v=item([...o,...b].find(i=>i.id==k));if(!v)return ''
let s=v.sublist?.length?v.sublist.map(j=>(j.subvalue==2?'选装·':'')+j.subname).join(' / '):v.value
return s.includes('<')?'':({'●':'标配','○':'选装','-':'无'})[s]??s}
let price=parseFloat(item(b[1])?.value)||null
return {d,n,id,name:map[id],price,sys:val(8424),chip:val(8436),tops:val(8437),lid:val(8440),cam:val(8464),mm:val(8439),us:val(8438),park:val(35),remote:val(8421),memory:val(8706),level:val(8419),brand:val(9050),lines:val(9052),energy:val(1149),km:val(8428),date:new Date().toLocaleDateString('sv-SE')}
}).filter(x=>x.name&&x.price>0&&x.price<500)
console.log(n,list.length,b[0].valueitems.length,list[0]?.name,list[0]?.price)
if(list.length){rows=rows.filter(x=>x.d!=d).concat(list);fs.writeFileSync('data.json',JSON.stringify(rows,null,1))}
}catch(e){console.log(n,e.message)}
await new Promise(r=>setTimeout(r,450))
}

