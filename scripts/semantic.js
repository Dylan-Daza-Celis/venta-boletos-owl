const {runPython}=require('../services/python');
const command=process.argv[2]||'check';
if(!['build','reason','check'].includes(command)) throw new Error('Comando desconocido.');
runPython(['semantic/engine/main.py',command],undefined,120000).then(result=>console.log(JSON.stringify(result,null,2))).catch(error=>{console.error(error.message);process.exitCode=1;});
