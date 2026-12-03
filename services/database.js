const fs = require('node:fs/promises');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { XMLParser, XMLBuilder } = require('fast-xml-parser');
const { runPython, root } = require('./python');
const parser = new XMLParser({ ignoreAttributes: false, attributeNamePrefix: '@_', parseTagValue: false, trimValues: false, processEntities: true });
const builder = new XMLBuilder({ ignoreAttributes: false, attributeNamePrefix: '@_', format: true, suppressEmptyNode: true });
const array = value => value == null || value === '' ? [] : Array.isArray(value) ? value : [value];
const idOf = value => value['@_id'];
const fields = { conciertos: ['nombre','artista','lugar','fecha','hora','descripcion','imagen','boletos'], compras: ['conciertoId','nombreComprador','correo','telefono','tipoBoleto','cantidad','fechaCompra'] };
class HttpError extends Error { constructor(status, message) { super(message); this.status = status; } }
function fail(message, status = 400) { throw new HttpError(status, message); }
function text(value, name, max = 300, optional = false) {
  if (typeof value !== 'string' || (!optional && !value.trim()) || value.length > max || /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(value)) fail(`Campo ${name} inválido.`);
  return value;
}
function integer(value, name, minimum) {
  if (!/^[0-9]+$/.test(String(value)) || !Number.isSafeInteger(Number(value)) || Number(value) < minimum || Number(value) > 1000000000) fail(`${name} debe ser entero y al menos ${minimum}.`);
  return String(value);
}
function canonical(resource, item, migration = false) {
  const allowed = new Set([...fields[resource], '@_id', ...(migration ? ['generalPrecio','generalDisponibles','vipPrecio','vipDisponibles'] : [])]);
  for (const key of Object.keys(item)) if (!allowed.has(key)) fail(`Campo no admitido: ${key}.`);
  const result = { '@_id': text(item['@_id'], 'id', 100) };
  for (const key of fields[resource]) {
    if (item[key] !== undefined) result[key] = item[key];
  }
  if (resource === 'conciertos') {
    for (const key of ['nombre','artista','lugar']) text(result[key], key);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(result.fecha) || !/^\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?$/.test(result.hora)) fail('Fecha u hora inválida.');
    const stamp = new Date(`${result.fecha}T${result.hora}Z`);
    if (!Number.isFinite(stamp.getTime()) || stamp.toISOString().slice(0, 10) !== result.fecha || Number(result.hora.slice(0,2))>23 || Number(result.hora.slice(3,5))>59 || Number(result.hora.slice(6,8)||0)>59) fail('Fecha u hora inválida.');
    if(result.hora.length===5)result.hora+=':00';
    if (result.descripcion !== undefined) text(result.descripcion, 'descripcion', 5000, true);
    if (result.imagen !== undefined) {
      text(result.imagen, 'imagen', 300, true);
      if (result.imagen && !/^\/images\/[\w% .-]+\.(jpg|jpeg|png|gif|webp|jfif)$/i.test(result.imagen)) fail('Selecciona una imagen local válida.');
    }
    const tickets = array(result.boletos?.boleto || result.boletos);
    if (!tickets.length || tickets.length > 2) fail('Agrega una o dos ofertas de boleto.');
    const kinds = new Set();
    result.boletos = { boleto: tickets.map(ticket => {
      if (!ticket || typeof ticket !== 'object' || Object.keys(ticket).some(k=>!['tipo','precio','disponibles'].includes(k))) fail('Oferta inválida.');
      if (!['General','VIP'].includes(ticket.tipo) || kinds.has(ticket.tipo)) fail('Tipo de boleto inválido o duplicado.');
      kinds.add(ticket.tipo);
      if (!/^\d+(\.\d+)?$/.test(String(ticket.precio)) || !Number.isFinite(Number(ticket.precio)) || Number(ticket.precio)>1000000000) fail('Precio inválido.');
      return { tipo: ticket.tipo, precio: String(ticket.precio), disponibles: integer(ticket.disponibles,'disponibles',0) };
    }) };
  } else {
    for (const key of ['conciertoId','nombreComprador','correo','telefono','fechaCompra']) text(result[key],key,300);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(result.correo)) fail('Correo inválido.');
    if (!/^[+()\d .-]{7,40}$/.test(result.telefono)) fail('Teléfono inválido.');
    if (!['General','VIP'].includes(result.tipoBoleto)) fail('Tipo de boleto inválido.');
    if (!Number.isFinite(Date.parse(result.fechaCompra))) fail('Fecha de compra inválida.');
    result.cantidad=integer(result.cantidad,'cantidad',1);
  }
  return result;
}
function encode(db) {
  return '<?xml version="1.0" encoding="UTF-8"?>\n<?xml-stylesheet type="text/xsl" href="/views/database.xsl"?>\n' + builder.build({ eventos: {
    '@_xmlns:xsi':'http://www.w3.org/2001/XMLSchema-instance','@_xsi:noNamespaceSchemaLocation':'../schema/database.xsd',
    conciertos: { concierto: db.conciertos }, compras: { compra: db.compras }
  } });
}
function decode(raw) {
  if (/<!DOCTYPE|<!ENTITY/i.test(raw)) fail('No se admiten entidades XML.');
  const doc=parser.parse(raw).eventos;
  function removeWhitespace(node) { if(!node || typeof node!=='object') return; if(typeof node['#text']==='string' && !node['#text'].trim()) delete node['#text']; for(const child of Object.values(node)) removeWhitespace(child); }
  removeWhitespace(doc);
  if (!doc) fail('XML sin raíz eventos.');
  for (const key of Object.keys(doc)) if (!['conciertos','compras','@_xmlns:xsi','@_xsi:noNamespaceSchemaLocation'].includes(key)) fail(`Elemento XML desconocido: ${key}.`);
  return { conciertos: array(doc.conciertos?.concierto).map(x=>canonical('conciertos',x,true)), compras: array(doc.compras?.compra).map(x=>canonical('compras',x,true)) };
}
function integrity(db) {
  const ids=new Set();
  for (const item of [...db.conciertos,...db.compras]) { if(ids.has(idOf(item))) fail('Identificador duplicado.'); ids.add(idOf(item)); }
  for (const purchase of db.compras) {
    const concert=db.conciertos.find(c=>idOf(c)===purchase.conciertoId);
    if (!concert?.boletos.boleto.some(t=>t.tipo===purchase.tipoBoleto)) fail('Compra con referencia inexistente.');
  }
}
const publicItem = item => { const { '@_id':id, ...rest }=item; return { id, ...rest, ...(item.boletos?{boletos:item.boletos.boleto}: {}) }; };
class Database {
  constructor(file=path.join(root,'data/database.xml'), onChange=()=>{}) { this.file=file; this.onChange=onChange; this.queue=Promise.resolve(); }
  async locked(work) {
    const previous=this.queue;
    let release; this.queue=new Promise(resolve=>{release=resolve;}); await previous;
    const lock=this.file+'.lock'; let handle;
    try {
      const deadline=Date.now()+10000;
      while (!handle) {
        try { handle=await fs.open(lock,'wx'); await handle.writeFile(JSON.stringify({pid:process.pid})); }
        catch(error) {
          if (error.code!=='EEXIST') throw error;
          try { const info=JSON.parse(await fs.readFile(lock,'utf8')); try { process.kill(info.pid,0); } catch(e) { if(e.code==='ESRCH') {await fs.unlink(lock); continue;} } } catch {}
          if (Date.now()>deadline) fail('Archivo XML ocupado por otro proceso.',503);
          await new Promise(r=>setTimeout(r,30));
        }
      }
      return await work();
    } finally { if(handle) {await handle.close(); await fs.unlink(lock).catch(()=>{});} release(); }
  }
  async read() { return decode(await fs.readFile(this.file,'utf8')); }
  async validateFile(file) { try{return await runPython(['semantic/engine/main.py','validate','--data',file]);}catch(error){error.status=error.code==='DocumentInvalid'?400:503;throw error;} }
  async write(db) {
    integrity(db); const temp=this.file+'.'+randomUUID()+'.tmp';
    try { const handle=await fs.open(temp,'wx'); try { await handle.writeFile(encode(db),'utf8'); await handle.sync(); } finally { await handle.close(); }
      await this.validateFile(temp); await fs.rename(temp,this.file); this.onChange();
    } finally { await fs.unlink(temp).catch(()=>{}); }
  }
  async initialize() {
    return this.locked(async()=>{
      const raw=await fs.readFile(this.file,'utf8'); const db=decode(raw); integrity(db);
      if(raw!==encode(db)) {
        const backups=path.join(path.dirname(this.file),'backups'); await fs.mkdir(backups,{recursive:true});
        await fs.writeFile(path.join(backups,'database-'+Date.now()+'-'+randomUUID()+'.xml'),raw,{flag:'wx'});
        await this.write(db);
      } else await this.validateFile(this.file);
    });
  }
  async mutate(resource, method, id, body={}) {
    return this.locked(async()=>{
      const db=await this.read(); const list=db[resource]; const index=list.findIndex(x=>idOf(x)===id);
      if(method!=='POST' && index<0) fail('Registro no encontrado.',404);
      const old=list[index];
      const offer=(purchase)=>db.conciertos.find(x=>idOf(x)===purchase.conciertoId)?.boletos.boleto.find(t=>t.tipo===purchase.tipoBoleto);
      const restore=()=>{const t=offer(old); if(!t) fail('Compra histórica sin oferta válida.',409); t.disponibles=integer(Number(t.disponibles)+Number(old.cantidad),'disponibles',0);};
      if(method==='DELETE') {
        if(resource==='conciertos' && db.compras.some(p=>p.conciertoId===id)) fail('Este concierto tiene ventas; solo se puede modificar.',409);
        if(resource==='compras') restore();
        list.splice(index,1); await this.write(db); return null;
      }
      if(!body || Array.isArray(body) || typeof body!=='object') fail('Cuerpo JSON inválido.');
      // Los campos auxiliares del formulario no se almacenan. Los UUID son del servidor.
      const input={...body};
      if(resource==='conciertos') for(const key of ['generalPrecio','generalDisponibles','vipPrecio','vipDisponibles']) delete input[key];
      if('id' in input || '@_id' in input || 'fechaCompra' in input) fail('Identificadores y fecha de compra son administrados por el servidor.');
      const item=canonical(resource,{'@_id':method==='POST'?randomUUID():id,...input,...(resource==='compras'?{fechaCompra:old?.fechaCompra || new Date().toISOString()}: {})});
      if(resource==='compras') {
        if(old) restore();
        const ticket=offer(item);
        if(!ticket) fail('Concierto o tipo de boleto inexistente.');
        if(Number(item.cantidad)>Number(ticket.disponibles)) fail('No hay suficientes boletos disponibles.');
        ticket.disponibles=String(Number(ticket.disponibles)-Number(item.cantidad));
      } else if(old) {
        const types=new Set(item.boletos.boleto.map(t=>t.tipo));
        if(db.compras.some(p=>p.conciertoId===id && !types.has(p.tipoBoleto))) fail('No puedes eliminar una oferta con ventas.',409);
      }
      if(method==='POST') list.push(item); else list[index]=item;
      await this.write(db); return publicItem(item);
    });
  }
}
module.exports={Database,publicItem,HttpError,decode,encode};
