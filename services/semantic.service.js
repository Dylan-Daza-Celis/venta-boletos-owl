const fs = require('node:fs/promises');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { runPython, root } = require('./python');
class SemanticService {
  constructor({ dataFile=path.join(root,'data/database.xml'), output=path.join(root,'semantic/generated'), key=path.join(root,'data/.identity-key') }={}) {
    this.dataFile=dataFile; this.output=output; this.key=key; this.state='pending'; this.error=null; this.running=null; this.dirty=false; this.queryCount=0;
  }
  args(command) { return ['semantic/engine/main.py',command,'--data',this.dataFile,'--output',this.output,'--key',this.key]; }
  async fingerprint() {
    const engine=path.join(root,'semantic/engine');
    const paths=[this.dataFile,path.join(root,'semantic/sonora.owl'),path.join(root,'schema/database.xsd'),path.join(root,'requirements.txt'),this.key,
      ...(await fs.readdir(engine)).filter(x=>/\.(py|java)$/.test(x)).sort().map(x=>path.join(engine,x))];
    const hash=createHash('sha256');
    for(const file of paths) { const bytes=await fs.readFile(file); hash.update(String(bytes.length)+':'); hash.update(bytes); }
    return hash.digest('hex');
  }
  invalidate() { this.dirty=true; this.state=this.running?'processing':'pending'; this.error=null; clearTimeout(this.timer); this.timer=setTimeout(()=>this.reason().catch(()=>{}),100); }
  async reason() {
    if(this.running) { this.dirty=true; return this.running; }
    clearTimeout(this.timer); this.dirty=true;
    this.running=(async()=>{
      do {
        this.dirty=false; this.state='processing'; this.error=null;
        try { await runPython(this.args('reason'),undefined,120000); }
        catch(error) { this.state='error'; this.error={code:error.code||'REASONER_FAILED',message:error.message}; if(!this.dirty) throw error; }
      } while(this.dirty);
      this.state='ready'; return true;
    })();
    try { return await this.running; } finally { this.running=null; }
  }
  async snapshot(requireFresh=true) {
    let pointer;
    try { pointer=JSON.parse(await fs.readFile(path.join(this.output,'current.json'),'utf8')); }
    catch { const e=new Error('Aún no hay un grafo generado.'); e.status=503; e.code='SEMANTIC_PENDING'; throw e; }
    if(!/^[a-f0-9]{16}-[a-f0-9]{10}$/.test(pointer.generation)) throw new Error('Puntero semántico inválido.');
    const fresh=pointer.fingerprint===await this.fingerprint() && pointer.status==='ready' && !this.dirty && this.state!=='processing' && this.state!=='error';
    if(requireFresh && !fresh) { const e=new Error(this.error?.message||'El grafo está pendiente o desactualizado. Ejecuta el razonador.'); e.status=503; e.code='SEMANTIC_STALE'; throw e; }
    return { directory:path.join(this.output,'runs',pointer.generation), pointer, fresh };
  }
  async status() {
    let snapshot, report=null;
    try { snapshot=await this.snapshot(false); report=JSON.parse(await fs.readFile(path.join(snapshot.directory,'reasoning-report.json'),'utf8')); } catch {}
    const state=this.state==='error'?'error':this.running?'processing':snapshot?.fresh?'ready':snapshot?'stale':'pending';
    return {state,reasoner:'HermiT',fresh:state==='ready',fingerprint:snapshot?.pointer.fingerprint||null, report:state==='ready'?report:null, error:this.error};
  }
  async view() { const snap=await this.snapshot(); const data=JSON.parse(await fs.readFile(path.join(snap.directory,'explorer.json'),'utf8'));if(snap.pointer.fingerprint!==await this.fingerprint()||this.dirty||this.state==='processing'){const e=new Error('Los datos cambiaron durante la lectura.');e.status=409;throw e;}return {snapshot:snap,data}; }
  async query(input) {
    if(this.queryCount>=2) {const e=new Error('Hay dos consultas en ejecución. Intenta de nuevo.');e.status=429;throw e;}
    const snap=await this.snapshot(); this.queryCount++;
    try {
      const result=await runPython([...this.args('query'),'--snapshot',snap.directory],input,10000);
      if(snap.pointer.fingerprint!==await this.fingerprint() || this.dirty || this.state==='processing') {const e=new Error('Los datos cambiaron durante la consulta.');e.status=409;throw e;}
      return {...result,fingerprint:snap.pointer.fingerprint,graph:input.graph||'full'};
    } finally {this.queryCount--;}
  }
}
module.exports={SemanticService};
