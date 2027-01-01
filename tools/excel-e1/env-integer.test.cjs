const {test}=require('node:test');const assert=require('node:assert/strict');const fs=require('node:fs');const vm=require('node:vm');
for(const file of ['app/index.html','app/test-photoquality/index.html'])test(file+' integer formatting',()=>{
 const s=fs.readFileSync(file,'utf8');const helper=s.match(/function envIntegerText\(v\)\{[^\n]+\}/)[0];const f=vm.runInNewContext('('+helper+')');
 for(const [v,expected] of [[22,'22'],['22.0','22'],['22.00','22'],['-5.0','-5'],['0.0','0'],['50.0','50'],['22.5','22.5'],['22.50','22.50'],['0.01','0.01'],['',''],[null,''],[undefined,''],['unknown','unknown']])assert.equal(f(v),expected);
 assert(s.includes('temperature:envIntegerText(r.temperature),humidity:envIntegerText(r.humidity)'));
 for(const m of s.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)){if(m[1].trim())new vm.Script(m[1]);}
});
