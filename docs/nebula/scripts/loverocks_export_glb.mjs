// Drive the loverocks studio headlessly: open the built site, wait for the rock, click Export GLB, save it.
// Run from a loverocks checkout after npm ci and npm run build; serve it with: node serve.mjs
// Usage: node loverocks_export_glb.mjs http://127.0.0.1:4173/ rock.glb [studio.png]
import {chromium} from 'playwright';
const [url,out,shot]=process.argv.slice(2);
const t0=Date.now();
const b=await chromium.launch({headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await b.newPage({viewport:{width:1280,height:800},acceptDownloads:true});
p.on('console',m=>{if(m.type()==='error')console.error('page:',m.text())});
await p.goto(url);
await p.waitForSelector('#glb:not([disabled])',{timeout:600000});
console.error('ready after',(Date.now()-t0)/1000,'s');
if(shot) await p.screenshot({path:shot});
const [dl]=await Promise.all([p.waitForEvent('download',{timeout:600000}),p.click('#glb')]);
await dl.saveAs(out);
console.error('saved',out,'after',(Date.now()-t0)/1000,'s');
await b.close();
