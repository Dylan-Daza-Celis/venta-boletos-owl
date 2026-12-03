const express=require('express');
const fs=require('node:fs/promises');
const path=require('node:path');
const {Database,publicItem}=require('./services/database');
const {SemanticService}=require('./services/semantic.service');
const {semanticRoutes,wrap}=require('./routes/semantic.routes');

async function createApp(options={}) {
  const app=express();
  const dataFile=options.dataFile||path.join(__dirname,'data/database.xml');
  const semantic=new SemanticService({dataFile,output:options.output,key:options.key});
  const database=new Database(dataFile,()=>{if(options.autoReason!==false)semantic.invalidate();else semantic.dirty=true;});
  let initializationError=null;
  try { await database.initialize(); }
  catch(error) {initializationError=error;semantic.state='error';semantic.error={code:'INITIALIZATION_FAILED',message:error.message};console.error('Inicialización:',error.message);}
  app.disable('x-powered-by');
  app.use(express.json({limit:'24kb',strict:true}));
  app.use((req,res,next)=>{res.set('X-Content-Type-Options','nosniff');next();});
  app.use('/api/semantic',semanticRoutes(semantic));
  app.use('/views',express.static(path.join(__dirname,'views')));
  app.get('/vendor/cytoscape.min.js',(req,res)=>res.sendFile(path.join(__dirname,'node_modules/cytoscape/dist/cytoscape.min.js')));
  app.get('/semantic/sonora.owl',(req,res)=>res.sendFile(path.join(__dirname,'semantic/sonora.owl')));
  app.get('/semantic/conciertos.rdf',wrap(async(req,res)=>{const snap=await semantic.snapshot();res.type('application/rdf+xml').sendFile(path.join(snap.directory,'conciertos.rdf'));}));
  app.use('/semantic',(req,res)=>res.status(404).json({error:'Archivo semántico no público.',code:'NOT_FOUND'}));
  app.use(express.static(path.join(__dirname,'public')));
  app.get('/catalogo',wrap(async(req,res)=>res.type('application/xml').send(await fs.readFile(dataFile,'utf8'))));
  app.get('/api/imagenes',wrap(async(req,res)=>{
    const files=await fs.readdir(path.join(__dirname,'public/images'),{withFileTypes:true});
    res.json(files.filter(f=>f.isFile()&&/\.(jpe?g|jfif|png|gif|webp)$/i.test(f.name)).map(f=>({nombre:f.name,ruta:'/images/'+encodeURIComponent(f.name)})));
  }));
  const resource=(req,res,next)=>['conciertos','compras'].includes(req.params.resource)?next():res.status(404).json({error:'Recurso no encontrado.',code:'NOT_FOUND'});
  app.use('/api/:resource',(req,res,next)=>{if(initializationError&&req.method!=='GET')return res.status(503).json({error:'La base necesita inicialización: '+initializationError.message,code:'INITIALIZATION_FAILED'});next();});
  app.get('/api/:resource',resource,wrap(async(req,res)=>res.json((await database.read())[req.params.resource].map(publicItem))));
  app.post('/api/:resource',resource,wrap(async(req,res)=>res.status(201).json(await database.mutate(req.params.resource,'POST',null,req.body))));
  app.put('/api/:resource/:id',resource,wrap(async(req,res)=>res.json(await database.mutate(req.params.resource,'PUT',req.params.id,req.body))));
  app.delete('/api/:resource/:id',resource,wrap(async(req,res)=>{await database.mutate(req.params.resource,'DELETE',req.params.id);res.status(204).end();}));
  app.use((error,req,res,next)=>{
    const status=error.status||500;
    if(status>=500) console.error(error.message);
    res.status(status).json({error:error.message||'No fue posible procesar la solicitud.',code:error.code|| (status===400?'VALIDATION_ERROR':'REQUEST_FAILED')});
  });
  app.locals.database=database; app.locals.semantic=semantic;
  if(options.autoReason!==false && !initializationError) {
    const status=await semantic.status();
    if(!status.fresh)semantic.reason().catch(error=>console.error('Motor semántico:',error.message));else semantic.state='ready';
  }
  return app;
}
if(require.main===module) createApp().then(app=>app.listen(Number(process.env.PORT)||3000,'127.0.0.1',()=>console.log(`SONORA disponible en http://localhost:${Number(process.env.PORT)||3000}`))).catch(error=>{console.error('No se pudo iniciar SONORA:',error.message);process.exitCode=1;});
module.exports={createApp};
