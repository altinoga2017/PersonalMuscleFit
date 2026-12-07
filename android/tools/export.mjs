import {chromium} from 'playwright';
import {mkdir, readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
const output=resolve('android/app/src/main/assets/models');
await mkdir(output,{recursive:true});
const browser=await chromium.launch({headless:true});
try {
  const page=await browser.newPage({acceptDownloads:true});
  page.on('pageerror',e=>console.error(e));
  await page.goto('http://127.0.0.1:8000/android/tools/export.html');
  await page.waitForFunction(()=>typeof window.exportExercise==='function');
  const names=await page.evaluate(()=>window.exerciseNames);
  if(names.length!==14) throw Error('Expected 14 exercises');
  for(const name of names) for(const anatomy of [true,false]){
    const download=page.waitForEvent('download',{timeout:120000});
    await page.evaluate(([n,a])=>window.exportExercise(n,a),[name,anatomy]);
    const file=await download;
    const path=resolve(output,file.suggestedFilename());
    await file.saveAs(path);
    const b=await readFile(path);
    if(b.toString('ascii',0,4)!=='glTF'||b.readUInt32LE(8)!==b.length) throw Error('Invalid GLB '+path);
    const json=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));
    if(!json.skins?.length||!json.animations?.[0]?.channels?.length) throw Error('Missing rig/animation '+path);
    for(const skin of json.skins) {
      if(!skin.joints?.length || skin.joints.some(j=>!json.nodes?.[j])) throw Error('Invalid joint references '+path);
    }
    for(const clip of json.animations) for(const channel of clip.channels) {
      if(!json.nodes?.[channel.target.node] || !clip.samplers?.[channel.sampler]) throw Error('Invalid animation channel '+path);
    }
    console.log(file.suggestedFilename(),b.length);
  }
} finally { await browser.close(); }
