const {astro}=require('iztro'); const fs=require('fs');
const cases=JSON.parse(fs.readFileSync(process.argv[2]+'/cases.json'));
const out=cases.map(c=>{
  const ti = c.h===0?0:(c.h===23?12:Math.floor((c.h+1)/2));
  const a=astro.bySolar(`${c.y}-${c.m}-${c.d}`,ti,c.g,true,'zh-CN');
  const pal={};
  for(const p of a.palaces){pal[p.earthlyBranch]={name:p.name,stem:p.heavenlyStem,stars:[...p.majorStars,...p.minorStars,...p.adjectiveStars].map(s=>[s.name,s.mutagen||'']),range:p.decadal.range}}
  return {ju:a.fiveElementsClass, ming:a.earthlyBranchOfSoulPalace, shen:a.earthlyBranchOfBodyPalace, pal, lunar:a.lunarDate};
});
fs.writeFileSync(process.argv[2]+'/iz.json',JSON.stringify(out));
