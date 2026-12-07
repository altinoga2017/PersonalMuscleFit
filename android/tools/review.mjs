import {chromium} from 'playwright';
import {mkdir,writeFile} from 'node:fs/promises';
const dir='android/build/visual-review';
await mkdir(dir,{recursive:true});
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage();
 await page.goto('http://127.0.0.1:8000/android/tools/export.html');
 await page.waitForFunction(()=>typeof window.renderReview==='function');
 for(const name of ['Push-up','Biceps curl','Goblet squat']) {
  for(const phase of [0,.25,.5,.75]) for(const angle of [0,Math.PI/2,Math.PI]) {
   for(const upgraded of [false,true]) {
    const neutral= name==='Biceps curl' && phase===0;
    const png=await page.evaluate(args=>window.renderReview(...args),[name,phase,angle,upgraded,neutral]);
    await writeFile(dir+'/'+name.toLowerCase().replaceAll(' ','-')+'-'+phase+'-'+Math.round(angle*180/Math.PI)+'-'+(upgraded?'v2':'baseline')+'.png',Buffer.from(png,'base64'));
   }
  }
 }
} finally {await browser.close();}
