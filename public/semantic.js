(() => {
  const namespace='http://sonora.local/conciertos#';
  const short=value=>String(value).replace(namespace,'').replace('http://www.w3.org/1999/02/22-rdf-syntax-ns#','rdf:').replace('http://www.w3.org/2000/01/rdf-schema#','rdfs:');
  const explorer=$('semantic-explorer');
  // Solo estructura fija. Los datos XML, RDF y SPARQL se insertan con textContent.
  explorer.innerHTML=`
    <div class="semantic-intro"><div><div class="eyebrow">XML · OWL · SPARQL</div><h2>Explorador semántico</h2><p class="semantic-note">Conocimiento clasificado por HermiT sobre los datos de SONORA.</p></div><button type="button" id="reason-button">Ejecutar razonador</button></div>
    <p id="semantic-status" class="semantic-status" role="status" aria-live="polite">Comprobando motor…</p>
    <nav id="semantic-tabs" class="semantic-tabs" role="tablist" aria-label="Explorador semántico"></nav>
    <div id="pane-ontology" class="semantic-pane" role="tabpanel"><h3>Ontología e individuos</h3><div class="links"><a href="/api/semantic/download/sonora.owl" download>Modelo OWL</a><a class="graph-download" href="/api/semantic/download/knowledge-base.owl" download>OWL con individuos</a><a class="graph-download" href="/api/semantic/download/asserted.ttl" download>Explícito</a><a class="graph-download" href="/api/semantic/download/inferred.ttl" download>Inferencias</a><a class="graph-download" href="/api/semantic/download/full.ttl" download>Grafo completo</a></div><h4>Jerarquía, definiciones y restricciones</h4><div id="ontology-classes"></div><h4>Propiedades, dominios y rangos</h4><div id="ontology-properties" class="semantic-table"></div><h4>Individuos</h4><div id="ontology-individuals" class="semantic-table"></div></div>
    <div id="pane-reasoner" class="semantic-pane" role="tabpanel" hidden><h3>Razonador HermiT</h3><div id="reasoner-stats" class="semantic-grid"></div><pre id="reasoner-report" class="semantic-note"></pre></div>
    <div id="pane-inferences" class="semantic-pane" role="tabpanel" hidden><h3>Inferencias materializadas</h3><p class="semantic-note">La referencia al axioma identifica una relación con el modelo; no es una justificación formal devuelta por HermiT. Las nuevas inferencias se distinguen de los hechos explícitos en la ontología y el grafo.</p><div class="semantic-tools"><label>Tipo<select id="inference-filter"><option value="">Todas</option><option value="classification">Clasificaciones</option><option value="relation">Relaciones inversas</option><option value="hierarchy">Jerarquía</option></select></label><button type="button" id="inference-compare" class="secondary">Comparar ConciertoConVIP</button></div><div id="inference-comparison"></div><div id="inference-results" class="semantic-table"></div></div>
    <div id="pane-queries" class="semantic-pane" role="tabpanel" hidden><h3>Consultas SPARQL 1.1</h3><div class="semantic-tools"><label>Pregunta de competencia<select id="query-choice"></select></label><label>Grafo<select id="query-graph"><option value="full">Completo razonado</option><option value="asserted">Explícito</option><option value="inferred">Nuevas inferencias</option></select></label></div><label for="query-editor">Editor SPARQL</label><textarea id="query-editor" class="semantic-code" spellcheck="false"></textarea><div class="semantic-tools"><button id="query-run" type="button">Ejecutar consulta</button><button id="query-copy" type="button" class="secondary">Copiar consulta</button><button id="query-compare" type="button" class="secondary">Comparar explícito y razonado</button></div><p id="query-message" role="status" class="semantic-note"></p><div id="query-results"></div></div>
    <div id="pane-graph" class="semantic-pane" role="tabpanel" hidden><h3>Grafo de conocimiento</h3><div class="semantic-tools"><label>Nodos<select id="graph-kind"><option value="">Todos</option><option value="class">Clases</option><option value="individual">Individuos</option></select></label><label>Relaciones<select id="graph-origin"><option value="">Explícitas e inferidas</option><option value="asserted">Solo explícitas</option><option value="inferred">Solo inferidas</option></select></label><button id="graph-fit" type="button" class="secondary">Ajustar vista</button><button id="graph-zoom-in" type="button" class="secondary">Acercar</button><button id="graph-zoom-out" type="button" class="secondary">Alejar</button></div><p class="semantic-legend"><span>■ Clase</span><span>■ Clase especializada</span><span>● Individuo · inferencias discontinuas</span></p><div class="semantic-graph-layout"><div id="knowledge-graph" role="img" aria-label="Grafo interactivo de la ontología"></div><aside id="node-detail">Selecciona un nodo para ver sus propiedades. Puedes arrastrar nodos y desplazar o ampliar el grafo.</aside></div></div>`;
  const panes=['ontology','reasoner','inferences','queries','graph'];
  const labels=['Ontología','Razonador','Inferencias','Consultas','Grafo'];
  let loadedVersion=null, cached={}, cy=null, polling=false, queryBusy=false;
  panes.forEach((name,i)=>{
    const tab=button(labels[i],()=>{
      panes.forEach(p=>{$('pane-'+p).hidden=p!==name;$('tab-'+p).setAttribute('aria-selected',String(p===name));});
      if(name==='graph'&&cy){cy.resize();cy.fit(undefined,35);}
    });tab.id='tab-'+name;tab.setAttribute('role','tab');tab.setAttribute('aria-controls','pane-'+name);tab.setAttribute('aria-selected',String(i===0));$('pane-'+name).setAttribute('aria-labelledby',tab.id);$('semantic-tabs').append(tab);
  });
  function empty(target,message='El conocimiento se mostrará cuando termine el razonamiento.') {$(target).replaceChildren(el('p',{class:'semantic-empty'},message));}
  function clearView() {
    loadedVersion=null;cached={};semanticTags={};semanticFresh=false;$('semantic-filter').disabled=true;$('semantic-filter').value='';renderConcerts();
    for(const id of ['ontology-classes','ontology-properties','ontology-individuals','reasoner-stats','inference-results','query-results']) empty(id);
    $('inference-comparison').replaceChildren();$('reasoner-report').textContent='';$('node-detail').textContent='Grafo pendiente de razonamiento.';if(cy){cy.destroy();cy=null;}
  }
  function renderInferences() {
    const kind=$('inference-filter').value;
    $('inference-results').replaceChildren(table(['Sujeto','Predicado','Objeto','Tipo','Axioma relacionado'],(cached.inferences||[]).filter(x=>!kind||x.kind===kind).map(x=>[short(x.subject),short(x.predicate),short(x.object),x.kind,x.relatedAxiom])));
  }
  function buildGraph() {
    if(typeof cytoscape==='undefined'){empty('knowledge-graph','No se pudo cargar Cytoscape. Ejecuta npm run setup.');return;}
    if(cy)cy.destroy();
    $('node-detail').textContent='Selecciona un nodo para ver sus propiedades. Puedes arrastrar nodos y desplazar o ampliar el grafo.';
    cy=cytoscape({container:$('knowledge-graph'),elements:[...cached.graph.nodes,...cached.graph.edges],layout:{name:'cose',animate:false,fit:true,padding:35},minZoom:.15,maxZoom:3,
      style:[{selector:'node',style:{'label':'data(label)','color':'#fff9f1','font-size':11,'text-wrap':'wrap','text-max-width':100,'background-color':'#61dafb','text-valign':'bottom','text-margin-y':7}},
        {selector:'node[kind="class"]',style:{'shape':'roundrectangle','background-color':'#ff4f9a','width':34,'height':28}},
        {selector:'node[?specialized]',style:{'background-color':'#ffd166'}},
        {selector:'edge',style:{'width':1.2,'line-color':'#77718b','target-arrow-color':'#77718b','target-arrow-shape':'triangle','curve-style':'bezier','label':'data(label)','font-size':9,'color':'#c1bcd2','text-background-color':'#0d0d15','text-background-opacity':.85}},
        {selector:'edge[origin="inferred"]',style:{'line-style':'dashed','line-color':'#61dafb','target-arrow-color':'#61dafb'}},
        {selector:':selected',style:{'border-width':3,'border-color':'#ffffff'}}]});
    cy.on('tap','node',event=>{
      const id=event.target.id(),individual=cached.individuals.find(x=>x.iri===id),cls=cached.classes.find(x=>x.iri===id);
      const content=[el('h4',{},individual?.name||cls?.name||short(id)),el('p',{},id)];
      if(individual)content.push(...individual.types.map(t=>el('p',{class:t.origin==='inferred'?'semantic-origin':''},short(t.iri)+' · '+(t.origin==='inferred'?'inferido':'explícito'))),...individual.properties.map(p=>el('p',{},p.property+': '+short(p.value)+' · '+p.origin)));
      if(cls)content.push(el('p',{},cls.comment),...cls.definitions.map(d=>el('pre',{},d)),...cls.restrictions.map(d=>el('pre',{},d)));
      $('node-detail').replaceChildren(...content);
    });
  }
  function filterGraph(){if(!cy)return;const kind=$('graph-kind').value,origin=$('graph-origin').value;cy.elements().show();cy.nodes().forEach(n=>{if(kind&&n.data('kind')!==kind)n.hide();});cy.edges().forEach(e=>{if((origin&&e.data('origin')!==origin)||!e.source().visible()||!e.target().visible())e.hide();});cy.fit(cy.elements(':visible'),35);}
  async function loadView(version) {
    const names=['classes','properties','individuals','inferences','graph','concertTags'];
    const responses=await Promise.all(names.map(n=>api('/api/semantic/'+n)));
    if(responses.some(x=>x.fingerprint!==version))throw new Error('La generación cambió mientras se cargaba el explorador.');
    const latest=await api('/api/semantic/status');if(!latest.fresh||latest.fingerprint!==version)throw new Error('Datos en actualización.');
    cached=Object.fromEntries(names.map((n,i)=>[n,responses[i].data]));loadedVersion=version;
    $('ontology-classes').replaceChildren(...cached.classes.map(c=>el('details',{class:'semantic-class'},[
      el('summary',{},c.name+(c.defined?' · clase definida':'')),el('p',{},c.comment),
      ...c.parents.map(p=>el('p',{class:p.origin==='inferred'?'semantic-origin':''},'Subclase de '+short(p.iri)+' · '+p.origin)),
      ...c.definitions.map(d=>el('code',{},'EquivalentTo: '+d)),...c.restrictions.map(r=>el('code',{},'SubClassOf: '+r)),
      c.disjoint.length?el('p',{},'Disjunta con: '+c.disjoint.join(', ')):null])));
    $('ontology-properties').replaceChildren(table(['Propiedad','Tipo','Dominio','Rango','Inversa','Funcional'],cached.properties.map(p=>[p.name,p.kind,p.domain.join(', '),p.range.join(', '),p.inverse.join(', '),p.functional?'Sí':'No'])));
    $('ontology-individuals').replaceChildren(table(['Individuo','Tipos explícitos','Tipos inferidos'],cached.individuals.map(i=>[i.name,i.types.filter(t=>t.origin==='asserted').map(t=>short(t.iri)).join(', '),el('span',{class:'semantic-origin'},i.types.filter(t=>t.origin==='inferred').map(t=>short(t.iri)).join(', '))])));
    semanticTags=cached.concertTags;semanticFresh=true;$('semantic-filter').disabled=false;renderConcerts();renderInferences();buildGraph();
  }
  async function poll() {
    if(polling)return;polling=true;
    try {
      const status=await api('/api/semantic/status');
      const words={ready:'Listo · ontología consistente',processing:'HermiT está procesando los datos actuales…',pending:'Pendiente de generación',stale:'Datos desactualizados · ejecuta el razonador',error:'Error del motor'};
      $('semantic-status').textContent=(words[status.state]||status.state)+(status.error?' · '+status.error.message:'');$('semantic-status').dataset.state=status.state;
      $('reason-button').disabled=status.state==='processing';$('query-run').disabled=!status.fresh||queryBusy;$('query-compare').disabled=!status.fresh||queryBusy;$('inference-compare').disabled=!status.fresh||queryBusy;
      document.querySelectorAll('.graph-download').forEach(a=>{a.setAttribute('aria-disabled',String(!status.fresh));a.tabIndex=status.fresh?0:-1;});
      if(!status.fresh){if(loadedVersion||Object.keys(cached).length)clearView();return;}
      const r=status.report;
      const metrics=[['Motor',r.reasoner+' '+r.reasonerVersion],['Consistencia',r.consistent?'Sí':'No'],['Tiempo',r.durationSeconds+' s'],['Explícitas',r.assertedTriples],['Nuevas inferencias',r.inferredTriples],['Grafo completo',r.fullTriples],['Clases',r.classes],['Individuos',r.individuals]];
      $('reasoner-stats').replaceChildren(...metrics.map(([label,value])=>el('div',{class:'semantic-stat'},[el('strong',{},value),el('span',{},label)])));
      $('reasoner-report').textContent='Última ejecución: '+new Date(r.executedAt).toLocaleString('es-MX')+'\nClases insatisfacibles: '+(r.unsatisfiableClasses.join(', ')||'ninguna')+'\nVersión de datos: '+r.fingerprint+'\n'+r.materialization;
      if(loadedVersion!==status.fingerprint)await loadView(status.fingerprint);
    } catch(error){clearView();$('semantic-status').textContent=error.message;$('semantic-status').dataset.state='error';}
    finally{polling=false;}
  }
  function renderAnswer(result) {
    const output=el('div');output.append(el('p',{class:'semantic-note'},`${result.count} resultado(s) · ${result.durationMs} ms · ${result.graph}${result.truncated?' · salida limitada a 500':''}`));
    if(result.type==='ASK')output.append(el('strong',{},result.boolean?'Verdadero':'Falso'));
    else if(result.type==='SELECT')output.append(el('div',{class:'semantic-table'},table(result.variables,result.rows.map(row=>result.variables.map(v=>short(row[v]?.value??'—'))))));
    else output.append(el('div',{class:'semantic-table'},table(['Sujeto','Predicado','Objeto'],result.triples.map(t=>[short(t.subject.value),short(t.predicate.value),short(t.object.value)]))),el('pre',{},result.turtle));
    return output;
  }
  async function query(compare=false,override=null,target='query-results') {
    queryBusy=true;$('query-message').textContent='Evaluando SPARQL…';$('query-run').disabled=true;$('query-compare').disabled=true;
    const text=override||$('query-editor').value;const version=loadedVersion;
    try {
      const run=graph=>api('/api/semantic/query',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:text,graph})});
      const results=compare?await Promise.all([run('asserted'),run('full')]):[await run($('query-graph').value)];
      if(!semanticFresh||loadedVersion!==version||results.some(x=>x.fingerprint!==version))throw new Error('Los datos cambiaron durante la consulta. Vuelve a ejecutarla.');
      $(target).replaceChildren(compare?el('div',{class:'semantic-comparison'},results.map((r,i)=>el('div',{},[el('h4',{},i?'Después · razonado':'Antes · explícito'),renderAnswer(r)]))):renderAnswer(results[0]));
      $('query-message').textContent='Consulta completada sobre la generación actual.';
    } catch(error){empty(target,error.message);$('query-message').textContent=error.message;}
    finally{queryBusy=false;poll();}
  }
  $('reason-button').addEventListener('click',async()=>{clearView();$('reason-button').disabled=true;try{await api('/api/semantic/reason',{method:'POST'});await poll();}catch(e){$('semantic-status').textContent=e.message;$('reason-button').disabled=false;}});
  $('inference-filter').addEventListener('change',renderInferences);
  $('query-run').addEventListener('click',()=>query());$('query-compare').addEventListener('click',()=>query(true));
  $('inference-compare').addEventListener('click',()=>query(true,'PREFIX s: <http://sonora.local/conciertos#> SELECT DISTINCT ?concierto WHERE { ?concierto a s:ConciertoConVIP . }','inference-comparison'));
  $('query-copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('query-editor').value);$('query-message').textContent='Consulta copiada.';}catch{$('query-editor').select();$('query-message').textContent='Selecciona y copia la consulta con Ctrl+C.';}});
  $('graph-kind').addEventListener('change',filterGraph);$('graph-origin').addEventListener('change',filterGraph);
  $('graph-fit').addEventListener('click',()=>{if(cy)cy.fit(cy.elements(':visible'),35);});$('graph-zoom-in').addEventListener('click',()=>{if(cy)cy.zoom(cy.zoom()*1.2);});$('graph-zoom-out').addEventListener('click',()=>{if(cy)cy.zoom(cy.zoom()/1.2);});
  $('semantic-filter').addEventListener('change',renderConcerts);
  explorer.addEventListener('click',event=>{if(event.target.closest('a[aria-disabled="true"]'))event.preventDefault();});
  window.addEventListener('semantic-invalidated',()=>{clearView();poll();});
  api('/api/semantic/queries').then(catalog=>{$('query-choice').replaceChildren(...catalog.map(q=>option(q.id,q.id+' · '+q.title)));const chooseQuery=()=>{$('query-editor').value=catalog.find(q=>q.id===$('query-choice').value).query;};$('query-choice').value='PC11';chooseQuery();$('query-choice').addEventListener('change',chooseQuery);}).catch(e=>{$('query-message').textContent=e.message;});
  clearView();poll();setInterval(poll,2000);
})();
