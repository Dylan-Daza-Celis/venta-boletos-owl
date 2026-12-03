const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {createApp}=require('../server');
const {Database,publicItem}=require('../services/database');
const {runPython}=require('../services/python');
const {SemanticService}=require('../services/semantic.service');

test('CRUD, inventario, concurrencia, persistencia, XSD y actualización HermiT',async t=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'sonora-api-'));
  const dataFile=path.join(dir,'database.xml'),output=path.join(dir,'generated'),key=path.join(dir,'identity-key');
  await fs.writeFile(dataFile,'<eventos><conciertos/><compras/></eventos>');
  const app=await createApp({dataFile,output,key,autoReason:false});
  const server=await new Promise(resolve=>{const s=app.listen(0,'127.0.0.1',()=>resolve(s));});
  const base='http://127.0.0.1:'+server.address().port;
  async function api(url,method='GET',body) {
    const response=await fetch(base+url,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
    return {status:response.status,body:response.status===204?null:await response.json()};
  }
  let concert,purchase;
  const input={nombre:'<img src=x onerror=alert(1)>',artista:'Grupo',lugar:'GNP',fecha:'2026-12-11',hora:'22:00',descripcion:'Texto <script> literal',imagen:'/images/morat.jpeg',boletos:[{tipo:'General',precio:'500',disponibles:'2'}]};
  const buyer={nombreComprador:'Persona',correo:'persona@example.test',telefono:'5555555555',tipoBoleto:'General',cantidad:'2'};
  try {
    await t.test('crear, modificar y rechazar entradas inválidas',async()=>{
      const created=await api('/api/conciertos','POST',input);assert.equal(created.status,201);concert=created.body;
      assert.match(concert.id,/^[a-f0-9-]{36}$/);assert.equal(concert.nombre,input.nombre);
      const edited=await api('/api/conciertos/'+concert.id,'PUT',{...input,nombre:'Concierto probado'});assert.equal(edited.status,200);assert.equal(edited.body.id,concert.id);
      for(const bad of [{...input,boletos:[...input.boletos,...input.boletos]},{...input,fecha:'2026-02-30'},{...input,boletos:[{tipo:'General',precio:'-1',disponibles:'0'}]},{...input,imagen:'javascript:alert(1)'},{...input,id:'suplantado'}])assert.equal((await api('/api/conciertos','POST',bad)).status,400);
      assert.equal((await api('/api/compras','POST',{...buyer,conciertoId:'inexistente'})).status,400);
      assert.equal((await api('/api/compras','POST',{...buyer,conciertoId:concert.id,correo:'malo'})).status,400);
    });
    await t.test('clasificación inicial real y consultas antes/después',async()=>{
      await app.locals.semantic.reason();assert.equal((await api('/api/semantic/status')).body.fresh,true);
      const query='PREFIX s: <http://sonora.local/conciertos#> SELECT ?c WHERE { ?c a s:ConciertoConDisponibilidad }';
      assert.equal((await api('/api/semantic/query','POST',{query,graph:'asserted'})).body.count,0);
      assert.equal((await api('/api/semantic/query','POST',{query,graph:'full'})).body.count,1);
      for(const endpoint of ['stats','classes','properties','individuals','inferences','graph','queries','concertTags'])assert.equal((await api('/api/semantic/'+endpoint)).status,200);
      for(const query of ['INSERT DATA { <urn:a> <urn:b> <urn:c> }','SELECT * WHERE { SERVICE <https://example.test> {?s ?p ?o} }','SELECT * FROM <file:///secret> WHERE {?s ?p ?o}'])assert.equal((await api('/api/semantic/query','POST',{query})).status,400);
      assert.equal((await fetch(base+'/semantic/generated/current.json')).status,404);
    });
    await t.test('agotar, invalidar resultados y retirar clasificaciones anteriores',async()=>{
      const created=await api('/api/compras','POST',{...buyer,conciertoId:concert.id});assert.equal(created.status,201);purchase=created.body;
      assert.equal((await api('/api/conciertos')).body[0].boletos[0].disponibles,'0');
      assert.equal((await api('/api/semantic/stats')).status,503);
      await app.locals.semantic.reason();
      const query='PREFIX s: <http://sonora.local/conciertos#> SELECT ?x WHERE {?x a s:ConciertoConDisponibilidad}';
      assert.equal((await api('/api/semantic/query','POST',{query})).body.count,0);
      assert.equal((await api('/api/semantic/query','POST',{query:query.replace('ConciertoConDisponibilidad','BoletoAgotado')})).body.count,1);
      assert.equal((await api('/api/compras','POST',{...buyer,conciertoId:concert.id,cantidad:'1'})).status,400);
      assert.equal((await api('/api/conciertos/'+concert.id,'DELETE')).status,409);
      // Las existencias restantes no se comparan con las ventas históricas.
      assert.equal((await api('/api/conciertos/'+concert.id,'PUT',{...input,boletos:[{tipo:'General',precio:'500',disponibles:'0'}]})).status,200);
    });
    await t.test('modificar compra, restaurar diferencias y persistir al reiniciar',async()=>{
      const edited=await api('/api/compras/'+purchase.id,'PUT',{...buyer,conciertoId:concert.id,cantidad:'1'});assert.equal(edited.status,200);assert.equal(edited.body.fechaCompra,purchase.fechaCompra);
      assert.equal((await api('/api/conciertos')).body[0].boletos[0].disponibles,'1');
      const restarted=new Database(dataFile);await restarted.initialize();const db=await restarted.read();
      assert.equal(publicItem(db.compras[0]).id,purchase.id);assert.equal(db.conciertos[0].boletos.boleto[0].disponibles,'1');
      const raw=await fs.readFile(dataFile,'utf8');assert.match(raw,/xml-stylesheet/);assert.doesNotMatch(raw,/<generalPrecio>/);
    });
    await t.test('cancelar restaura inventario e inferencias sin residuos',async()=>{
      assert.equal((await api('/api/compras/'+purchase.id,'DELETE')).status,204);
      assert.equal((await api('/api/conciertos')).body[0].boletos[0].disponibles,'2');
      await app.locals.semantic.reason();
      const query='PREFIX s: <http://sonora.local/conciertos#> SELECT ?x WHERE {?x a s:ConciertoConDisponibilidad}';
      assert.equal((await api('/api/semantic/query','POST',{query})).body.count,1);
      assert.equal((await api('/api/semantic/query','POST',{query:query.replace('ConciertoConDisponibilidad','BoletoAgotado')})).body.count,0);
      assert.equal((await api('/api/semantic/query','POST',{query:query.replace('ConciertoConDisponibilidad','CompradorVIP')})).body.count,0);
    });
    await t.test('compras simultáneas serializadas y cambio de oferta',async()=>{
      const results=await Promise.all([api('/api/compras','POST',{...buyer,conciertoId:concert.id}),api('/api/compras','POST',{...buyer,conciertoId:concert.id})]);
      assert.deepEqual(results.map(x=>x.status).sort(),[201,400]);const active=results.find(x=>x.status===201).body;
      const c=(await api('/api/conciertos')).body[0];const {id,...body}=c;
      assert.equal((await api('/api/conciertos/'+id,'PUT',{...body,boletos:[...body.boletos,{tipo:'VIP',precio:'1500',disponibles:'1'}]})).status,200);
      assert.equal((await api('/api/compras/'+active.id,'PUT',{...buyer,conciertoId:id,tipoBoleto:'VIP',cantidad:'1'})).status,200);
      const updated=(await api('/api/conciertos')).body[0];assert.equal(updated.boletos[0].disponibles,'2');assert.equal(updated.boletos[1].disponibles,'0');
      assert.equal((await api('/api/compras/'+active.id,'DELETE')).status,204);
      const stores=[new Database(dataFile),new Database(dataFile)];
      const writes=await Promise.allSettled(stores.map(store=>store.mutate('compras','POST',null,{...buyer,conciertoId:id})));
      assert.equal(writes.filter(x=>x.status==='fulfilled').length,1);
      await stores[0].mutate('compras','DELETE',writes.find(x=>x.status==='fulfilled').value.id);
      assert.equal((await api('/api/conciertos/'+id,'DELETE')).status,204);assert.equal((await api('/api/conciertos')).body.length,0);
      assert.equal((await runPython(['semantic/engine/main.py','validate','--data',dataFile])).valid,true);
    });
  } finally {clearTimeout(app.locals.semantic.timer);server.closeAllConnections();await new Promise(r=>server.close(r));await fs.rm(dir,{recursive:true,force:true});}
});

test('regeneraciones concurrentes: bloqueo entre procesos y publicación íntegra',async()=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'sonora-concurrency-'));
  const dataFile=path.join(dir,'database.xml'),output=path.join(dir,'generated'),key=path.join(dir,'key');
  try {
    await fs.copyFile(path.resolve('tests/fixture.xml'),dataFile);
    const a=new SemanticService({dataFile,output,key}),b=new SemanticService({dataFile,output,key});
    const results=await Promise.allSettled([a.reason(),b.reason()]);
    assert.equal(results.filter(x=>x.status==='fulfilled').length,1);
    assert.match(results.find(x=>x.status==='rejected').reason.message,/regeneración semántica/);
    const winner=results[0].status==='fulfilled'?a:b;assert.equal((await winner.status()).fresh,true);
    const snap=await winner.snapshot();
    const report=JSON.parse(await fs.readFile(path.join(snap.directory,'reasoning-report.json'),'utf8'));
    assert.equal(report.fullTriples,report.assertedTriples+report.inferredTriples);
  } finally {await fs.rm(dir,{recursive:true,force:true});}
});
