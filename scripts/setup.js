const {spawnSync}=require('node:child_process');
const fs=require('node:fs');
const path=require('node:path');
const {pythonPath,root,runPython}=require('../services/python');
function run(exe,args) {
  const result=spawnSync(exe,args,{cwd:root,stdio:'inherit',shell:false,windowsHide:true});
  if(result.error) throw result.error;
  if(result.status!==0) throw new Error(`Falló ${exe} (código ${result.status}).`);
}
async function setup() {
  if(!process.env.npm_execpath) throw new Error('Ejecuta este instalador mediante npm run setup.');
  run(process.execPath,[process.env.npm_execpath,'ci']);
  if(!fs.existsSync(pythonPath())) run(process.env.SONORA_BOOTSTRAP_PYTHON||'python',['-m','venv','.venv']);
  run(pythonPath(),['-m','pip','install','-r','requirements.txt']);
  // Java puede estar en PATH, JAVA_HOME, JAVA_EXE o .runtime/java/*/bin.
  try {console.log(await runPython(['semantic/engine/main.py','check'],undefined,60000));}
  catch(error) {
    console.error(error.message);
    throw new Error('Instala Java 17 o ejecuta powershell -File scripts/install-java.ps1 y repite npm run setup.');
  }
  await new (require('../services/database').Database)().initialize();
  console.log(await runPython(['semantic/engine/main.py','reason'],undefined,120000));
  console.log('SONORA configurado. Inicia con npm start.');
}
setup().catch(error=>{console.error(error.message);process.exitCode=1;});
