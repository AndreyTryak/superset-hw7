const {chromium}=require('playwright'), fs=require('fs'),cp=require('child_process');
const assert=require('node:assert/strict')
process.chdir(require('path').join(__dirname,'..'))
const ref=JSON.parse(fs.readFileSync('results/sql.json','utf8'))
const args=['-o','BatchMode=yes','-o','StrictHostKeyChecking=yes']
if(process.env.HW7_BI_SOCKET)args.push('-S',process.env.HW7_BI_SOCKET)
if(process.env.HW7_KEY)args.push('-o','IdentitiesOnly=yes','-i',process.env.HW7_KEY)
function remote(file){
 return cp.execFileSync('ssh',[...args,'team@2.59.80.29','cat hw7-andrey/.runtime/'+file],{encoding:'utf8'}).trim()
}
const ids=JSON.parse(remote('ids.json'))
;(async()=>{
const view=process.argv.includes('--view')
const browser=await chromium.launch({channel:'chrome',headless:!view})
try {
 const context=await browser.newContext({viewport:{width:1512,height:1110},deviceScaleFactor:1,locale:'en-US'})
 const page=await context.newPage()
 const base='http://127.0.0.1:18122'
 const charts={}
 page.on('response',async r=>{
  if(!r.url().includes('/api/v1/chart/data')||r.request().method()!=='POST')return;
  try{
   const body=r.request().postDataJSON()
   const id=body.form_data?.slice_id||new URL(r.url()).searchParams.get('slice_id')
   if(!ids.charts.includes(Number(id)))return
   const res=await r.json()
   const rr=res.result?.[0]
   const key=id||body.form_data?.viz_type
   if(!rr?.data){console.log('Error',r.status(),JSON.stringify(res).slice(0,350));return}
   charts[key]=rr.data
   console.log(key, rr.data.length, rr.data[0])
  }catch(e){console.log(e.message)}
 })
 await page.goto(base+'/login/',{timeout:100000})
 const password=remote('password')
 if(new URL(page.url()).origin!==base)throw Error('wrong origin')
 await page.locator('#username').fill('user22')
 await page.locator('#password').fill(password)
 await Promise.all([page.waitForURL(u=>!u.pathname.startsWith('/login'),{timeout:35000}),page.locator('input[type=submit],button[type=submit]').first().click()])
 await page.goto(base+'/superset/dashboard/user22-nyc-taxi/',{timeout:100000,waitUntil:'domcontentloaded'})
 if(view) {
   await page.waitForEvent('close',{timeout:0})
   return
 }
 for(let i=0;i<60&&Object.keys(charts).length<7;i++){
   await page.mouse.wheel(0,500)
   await page.waitForTimeout(1000)
   if(i===18 && !Object.keys(charts).length)break
 }
 await page.mouse.wheel(0,-50000)
 await page.waitForTimeout(2400)
 assert((await page.locator('body').innerText()).includes('JFK Airport'))
 assert.equal(Object.keys(charts).length,7)
 const [count,amount,avg,hours,vendors,boroughs,zones]=ids.charts.map(id=>charts[id])
 assert.equal(count[0]['Поездки'],ref.totals[0].trips)
 assert.equal(Math.round(amount[0]['Сумма, $']*100),ref.totals[0].cents)
 assert.equal(+avg[0]['Средняя дистанция'].toFixed(6),ref.totals[0].avg_distance)
 const pairs=(rows,key,val)=>rows.map(r=>[String(r[key]),r[val]]).sort()
 assert.deepEqual(hours.map(x=>[Number(x.hour_label),x['Поездки']]).sort(),ref.hours.map(x=>[x.pickup_hour,x.trips]).sort())
 assert.deepEqual(pairs(vendors,'vendor','Поездки'),pairs(ref.vendors,'vendor','trips'))
 assert.deepEqual(boroughs.map(x=>[x.borough,Math.round(x['Сумма, $']*100)]).sort(),pairs(ref.boroughs,'borough','cents'))
 assert.deepEqual(zones.map(x=>[x.zone_id,x.zone_name,x.borough,x['Поездки']]),ref.zones.map(x=>[x.pickup_zone_id,x.zone_name,x.borough,x.trips]))
 console.log('PASS - all 7 chart responses match SQL')
 fs.mkdirSync('screenshots',{recursive:true})
 await page.screenshot({path:'screenshots/dashboard.png',fullPage:true})
 fs.writeFileSync('results/charts.json',JSON.stringify(charts,null,2))
 await page.locator('.ant-select-selector').first().click({timeout:6000})
 await page.locator('.ant-select-item-option').filter({hasText:'Queens'}).first().click({timeout:6000})
 await page.keyboard.press('Escape')
 await page.getByRole('button',{name:'Apply filters'}).first().click({timeout:6000})
 await page.getByText('13,464',{exact:true}).first().waitFor({timeout:20000})
 await page.getByText('935,125.50',{exact:true}).first().waitFor({timeout:15000})
 console.log('PASS - Queens filter')
 await page.waitForTimeout(1200)
 await page.screenshot({path:'screenshots/queens.png',fullPage:true})
 const exp=await context.request.get(base+'/api/v1/dashboard/export/?q=!('+ids.dashboard+')')
 if(exp.ok() && (exp.headers()['content-type']||'').includes('zip'))fs.writeFileSync('results/user22.zip',await exp.body())
 else throw Error('Dashboard export failed, HTTP '+exp.status())
}finally{await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,460));process.exitCode=1})
