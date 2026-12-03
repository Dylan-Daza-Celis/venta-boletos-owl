const express=require('express');
const fs=require('node:fs/promises');
const path=require('node:path');
const {root}=require('../services/python');
const wrap=fn=>(req,res,next)=>Promise.resolve(fn(req,res)).catch(next);
function semanticRoutes(service) {
  const router=express.Router();
  router.use((req,res,next)=>{res.set('Cache-Control','no-store');next();});
  router.get('/status',wrap(async(req,res)=>res.json(await service.status())));
  router.get('/stats',wrap(async(req,res)=>{const snap=await service.snapshot();res.json(JSON.parse(await fs.readFile(path.join(snap.directory,'reasoning-report.json'),'utf8')));}));
  for(const kind of ['classes','properties','individuals','inferences','graph','concertTags']) {
    router.get('/'+kind,wrap(async(req,res)=>{const {snapshot,data}=await service.view();res.json({fingerprint:snapshot.pointer.fingerprint,data:data[kind]});}));
  }
  router.get('/queries',wrap(async(req,res)=>{
    const catalog=JSON.parse(await fs.readFile(path.join(root,'semantic/queries/catalog.json'),'utf8'));
    res.json(await Promise.all(catalog.map(async q=>({...q,query:await fs.readFile(path.join(root,'semantic/queries',q.id+'.rq'),'utf8')}))));
  }));
  router.post('/query',wrap(async(req,res)=>{
    if(!req.body || typeof req.body.query!=='string' || Buffer.byteLength(req.body.query)>16000 || !['asserted','inferred','full'].includes(req.body.graph||'full')) return res.status(400).json({error:'Consulta o grafo inválido.',code:'INVALID_QUERY'});
    try {res.json(await service.query(req.body));} catch(error) {if(!error.status)error.status=400;throw error;}
  }));
  router.post('/reason',wrap(async(req,res)=>{service.reason().catch(()=>{});res.status(202).json({state:'processing',message:'HermiT en ejecución. Consulta /api/semantic/status.'});}));
  router.get('/download/:file',wrap(async(req,res)=>{
    if(req.params.file==='sonora.owl') return res.download(path.join(root,'semantic/sonora.owl'));
    const allowed=new Set(['asserted.ttl','inferred.ttl','full.ttl','knowledge-base.owl','conciertos.rdf']);
    if(!allowed.has(req.params.file)) return res.status(404).json({error:'Archivo no disponible.',code:'NOT_FOUND'});
    const snap=await service.snapshot();res.download(path.join(snap.directory,req.params.file));
  }));
  return router;
}
module.exports={semanticRoutes,wrap};
