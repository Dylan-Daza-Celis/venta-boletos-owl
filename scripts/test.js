const {spawnSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const {root,pythonPath}=require('../services/python');
const report={executedAt:new Date().toISOString(),stages:[]};
fs.mkdirSync(path.join(root,'.runtime'),{recursive:true});
function run(name,exe,args) {
  const started=Date.now();const result=spawnSync(exe,args,{cwd:root,encoding:'utf8',maxBuffer:8*1024*1024,windowsHide:true,env:{...process.env,PYTHONIOENCODING:'utf-8'}});
  const output=(result.stdout||'')+(result.stderr||'');
  fs.writeFileSync(path.join(root,'.runtime',`test-${name}.log`),output);
  const tests=Number(output.match(/# tests (\d+)/)?.[1]||output.match(/Ran (\d+) tests/)?.[1]||0);
  const skipped=Number(output.match(/# skipped (\d+)/)?.[1]||0);
  report.stages.push({name,exitCode:result.status,tests,skipped,durationMs:Date.now()-started,error:result.error?.message||null});
  fs.writeFileSync(path.join(root,'.runtime/test-summary.json'),JSON.stringify(report,null,2));
  console.log(`${name}: ${result.status===0?'PASS':'FAIL'} · ${tests} pruebas · ${skipped} omitidas · ${Date.now()-started} ms`);
  if(result.error||result.status!==0){console.error(output||result.error?.message);process.exit(result.status||1);}
}
// El entorno de pruebas de Windows puede restringir realpath de los directorios padre.
run('operational',process.execPath,['--preserve-symlinks','--preserve-symlinks-main','--test','tests/operational.test.js']);
run('semantic',pythonPath(),['-m','unittest','discover','-s','tests','-p','test_*.py','-v']);
run('browser',process.execPath,['--preserve-symlinks','--preserve-symlinks-main','--test','tests/browser.test.js']);
