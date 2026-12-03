const $=id=>document.getElementById(id);
let concerts=[], purchases=[], images=[], editingConcertId=null, editingPurchaseId=null;
let semanticTags={}, semanticFresh=false;
function el(tag,attrs={},children=[]) {
  const node=document.createElement(tag);
  for(const [key,value] of Object.entries(attrs)) {
    if(key.startsWith('on')) node.addEventListener(key.slice(2),value);
    else if(key==='class') node.className=value;
    else if(key==='text') node.textContent=value;
    else node.setAttribute(key,value);
  }
  for(const child of [children].flat(Infinity)) if(child!==null && child!==undefined) node.append(child instanceof Node?child:document.createTextNode(String(child)));
  return node;
}
const button=(label,action,kind='secondary')=>el('button',{type:'button',class:kind,onclick:action},label);
const option=(value,label)=>el('option',{value},label);
const money=value=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN'}).format(Number(value));
async function api(url,options={}) {
  const response=await fetch(url,{cache:'no-store',...options});
  const data=response.status===204?null:await response.json();
  if(!response.ok) throw new Error(data.error?.message||data.error||'Error del servidor.');
  return data;
}
function table(headers,rows) {
  return el('table',{},[el('thead',{},el('tr',{},headers.map(h=>el('th',{scope:'col'},h)))),el('tbody',{},rows.map(row=>el('tr',{},row.map(cell=>el('td',{},cell??'—')))))]);
}
function renderConcerts() {
  const filter=$('semantic-filter')?.value||'';
  const visible=concerts.filter(c=>!filter||(semanticFresh&&(semanticTags[c.id]||[]).some(t=>t.class===filter)));
  $('concerts').replaceChildren(...visible.map(c=>{
    const image=c.imagen?el('img',{class:'card-image',src:c.imagen,alt:'Imagen de '+c.nombre}):el('div',{class:'card-placeholder'},'SONORA');
    const tags=semanticFresh?(semanticTags[c.id]||[]).map(t=>el('span',{class:'semantic-badge',title:'Clasificación inferida por HermiT: '+t.class},t.label)):[];
    return el('article',{class:'card concert-card'},[image,el('div',{class:'concert-info'},[
      el('h3',{},c.nombre),el('p',{},el('strong',{},c.artista)),el('p',{},['📍 '+c.lugar,el('br'),'📅 '+c.fecha+' · '+c.hora]),
      el('p',{},c.descripcion||'Música en vivo, una experiencia para recordar.'),el('div',{class:'semantic-badges'},tags),
      c.boletos.map(t=>el('div',{class:'ticket'},[el('span',{},[t.tipo,el('br'),el('strong',{},money(t.precio)),' · '+t.disponibles+' disponibles']),button('Comprar',()=>choose(c.id,t.tipo),'')]))]),
      el('div',{class:'concert-actions'},[button('Modificar evento',()=>editConcert(c.id)),' ',button('Cancelar evento',()=>removeConcert(c.id),'danger')])]);
  }));
  if(!visible.length) $('concerts').append(el('p',{class:'empty'},filter?'Ningún concierto con esta clasificación.':'Aún no hay conciertos publicados.'));
}
function render() {
  renderConcerts();
  const selected=$('concert-select').value;
  $('concert-select').replaceChildren(option('','Selecciona un concierto'),...concerts.map(c=>option(c.id,c.nombre+' · '+c.artista)));
  $('concert-select').value=selected;updateTickets();
  $('comparison').replaceChildren(table(['Concierto','Artista','Zona','Precio','Disponibles'],concerts.flatMap(c=>c.boletos.map(t=>[c.nombre,c.artista,t.tipo,money(t.precio),t.disponibles]))));
  $('purchases').replaceChildren(...purchases.map(p=>{
    const concert=concerts.find(c=>c.id===p.conciertoId),ticket=concert?.boletos.find(t=>t.tipo===p.tipoBoleto);
    return el('article',{class:'card purchase'},[el('h3',{},concert?.nombre||'Concierto no disponible'),el('p',{},[el('strong',{},concert?.artista||''),' · '+(concert?.fecha||'')]),
      el('p',{},'Zona '+p.tipoBoleto+' · '+p.cantidad+' boleto(s)'),el('p',{},'Total: '+(ticket?money(Number(ticket.precio)*Number(p.cantidad)):'No disponible')),
      el('p',{},['Comprador: '+p.nombreComprador,el('br'),p.correo+' · '+p.telefono]),el('small',{},'ID de compra: '+p.id),el('br'),el('br'),
      button('Modificar compra',()=>editPurchase(p.id)),' ',button('Cancelar compra',()=>cancelPurchase(p.id),'danger')]);
  }));
  if(!purchases.length)$('purchases').append(el('p',{class:'empty'},'Todavía no tienes compras registradas.'));
}
function renderImageOptions(selected='') {$('image-select').replaceChildren(option('','Sin imagen'),...images.map(i=>option(i.ruta,i.nombre)));$('image-select').value=selected;}
async function loadAll() {
  try {[concerts,purchases,images]=await Promise.all([api('/api/conciertos'),api('/api/compras'),api('/api/imagenes')]);renderImageOptions($('image-select').value);render();}
  catch(e){$('message').textContent=e.message;}
}
function choose(id,type){$('concert-select').value=id;updateTickets();$('ticket-select').value=type;$('purchase-form').scrollIntoView({behavior:'smooth'});}
function updateTickets(){const c=concerts.find(c=>c.id===$('concert-select').value);$('ticket-select').replaceChildren(option('','Selecciona una zona'),...(c?c.boletos.map(t=>option(t.tipo,t.tipo+' · '+money(t.precio))):[]));}
function editConcert(id) {
  const c=concerts.find(c=>c.id===id),general=c.boletos.find(t=>t.tipo==='General'),vip=c.boletos.find(t=>t.tipo==='VIP');
  editingConcertId=id;const form=$('concert-form');
  for(const field of ['nombre','artista','lugar','fecha','hora','descripcion'])form.elements[field].value=c[field]||'';
  renderImageOptions(c.imagen||'');
  form.elements.generalPrecio.value=general?.precio??'';form.elements.generalDisponibles.value=general?.disponibles??'';
  form.elements.generalPrecio.required=!vip;form.elements.generalDisponibles.required=!vip;
  form.elements.vipPrecio.value=vip?.precio??'';form.elements.vipDisponibles.value=vip?.disponibles??'';
  $('concert-form-title').textContent='Modificar concierto';$('concert-submit').textContent='Guardar cambios';$('concert-cancel').hidden=false;form.scrollIntoView({behavior:'smooth'});
}
function cancelConcertEdit(){editingConcertId=null;$('concert-form').reset();$('concert-form').elements.generalPrecio.required=true;$('concert-form').elements.generalDisponibles.required=true;$('concert-form-title').textContent='Crear un concierto';$('concert-submit').textContent='Publicar concierto';$('concert-cancel').hidden=true;}
function editPurchase(id){const p=purchases.find(p=>p.id===id);editingPurchaseId=id;$('concert-select').value=p.conciertoId;updateTickets();$('ticket-select').value=p.tipoBoleto;for(const field of ['cantidad','nombreComprador','correo','telefono'])$('purchase-form').elements[field].value=p[field];$('purchase-form-title').textContent='Modificar compra';$('purchase-submit').textContent='Guardar cambios';$('purchase-cancel').hidden=false;$('purchase-form').scrollIntoView({behavior:'smooth'});}
function cancelPurchaseEdit(){editingPurchaseId=null;$('purchase-form').reset();$('purchase-form-title').textContent='Comprar boletos';$('purchase-submit').textContent='Confirmar compra';$('purchase-cancel').hidden=true;}
function clearSemantic() {
  semanticFresh=false;semanticTags={};if($('semantic-filter')){$('semantic-filter').value='';$('semantic-filter').disabled=true;}renderConcerts();
  window.dispatchEvent(new Event('semantic-invalidated'));
}
async function mutate(url,method,body) {await api(url,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});clearSemantic();await loadAll();}
async function removeConcert(id){if(!confirm('¿Eliminar este concierto?'))return;try{await mutate('/api/conciertos/'+id,'DELETE');$('message').textContent='Concierto eliminado.';}catch(e){$('message').textContent=e.message;}}
async function cancelPurchase(id){if(!confirm('¿Cancelar esta compra? Los boletos volverán a estar disponibles.'))return;try{await mutate('/api/compras/'+id,'DELETE');$('message').textContent='Compra cancelada y boletos restaurados.';}catch(e){$('message').textContent=e.message;}}
$('concert-select').addEventListener('change',updateTickets);
$('concert-form').addEventListener('submit',async event=>{
  event.preventDefault();const f=Object.fromEntries(new FormData(event.target));const boletos=[];
  for(const [prefix,tipo] of [['general','General'],['vip','VIP']]) {
    const precio=f[prefix+'Precio'],disponibles=f[prefix+'Disponibles'];
    if(precio!==''||disponibles!=='')boletos.push({tipo,precio,disponibles});
  }
  const body=Object.fromEntries(['nombre','artista','lugar','fecha','hora','imagen','descripcion'].map(k=>[k,f[k]]));body.boletos=boletos;
  try{await mutate(editingConcertId?'/api/conciertos/'+editingConcertId:'/api/conciertos',editingConcertId?'PUT':'POST',body);cancelConcertEdit();$('message').textContent='Concierto guardado correctamente.';}catch(e){$('message').textContent=e.message;}
});
$('purchase-form').addEventListener('submit',async event=>{
  event.preventDefault();const body=Object.fromEntries(new FormData(event.target));const editing=Boolean(editingPurchaseId);
  try{await mutate(editing?'/api/compras/'+editingPurchaseId:'/api/compras',editing?'PUT':'POST',body);cancelPurchaseEdit();$('message').textContent=editing?'Compra actualizada correctamente.':'Compra registrada. ¡Disfruta el concierto!';}catch(e){$('message').textContent=e.message;}
});
loadAll();
