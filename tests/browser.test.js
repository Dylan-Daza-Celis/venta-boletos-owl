const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const fsSync=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const {chromium}=require('playwright-core');
const {createApp}=require('../server');
const browserPath=process.env.SONORA_BROWSER||[
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/chromium','/usr/bin/google-chrome'
].find(x=>fsSync.existsSync(x));

test('interfaz real: CRUD seguro, consultas, inferencias, grafo y móvil',{skip:!browserPath?'Configura SONORA_BROWSER con un navegador Chromium instalado.':false,timeout:120000},async()=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'sonora-browser-'));
  const dataFile=path.join(dir,'database.xml');await fs.copyFile(path.resolve('tests/fixture.xml'),dataFile);
  const app=await createApp({dataFile,output:path.join(dir,'generated'),key:path.join(dir,'key')});
  const server=await new Promise(resolve=>{const s=app.listen(0,'127.0.0.1',()=>resolve(s));});
  let browser;
  try {
    console.log('Navegador: iniciando Chrome');
    browser=await chromium.launch({executablePath:browserPath,headless:true});
    const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];
    page.on('pageerror',e=>{errors.push(e.message);console.error('Browser:',e.message);});
    await page.goto('http://127.0.0.1:'+server.address().port);
    console.log('Navegador: página cargada');
    try {await page.locator('#semantic-status[data-state=ready]').waitFor({timeout:60000});}
    catch(error){console.error('Estado:',await page.locator('#semantic-status').textContent());console.error('API:',await app.locals.semantic.status());throw error;}
    await page.locator('#ontology-classes details').first().waitFor({state:'attached'});
    assert.equal(await page.locator('#ontology-classes details').count(),20);
    assert.equal(await page.locator('.concert-card').count(),2);
    assert.ok(await page.locator('.semantic-badge').count()>0);
    console.log('Navegador: ontología y etiquetas verificadas');
    await page.selectOption('#semantic-filter','ConciertoConVIP');assert.equal(await page.locator('.concert-card').count(),1);
    await page.selectOption('#semantic-filter','');
    await page.click('#tab-inferences');await page.click('#inference-compare');
    await page.locator('#inference-comparison table').first().waitFor();
    assert.equal(await page.locator('#inference-comparison tbody').first().locator('tr').count(),0);
    assert.equal(await page.locator('#inference-comparison tbody').nth(1).locator('tr').count(),1);
    await page.click('#tab-queries');await page.selectOption('#query-choice','PC23');await page.click('#query-run');
    await page.locator('#query-results strong').waitFor();assert.equal(await page.locator('#query-results strong').textContent(),'Verdadero');
    await page.selectOption('#query-choice','PC24');await page.click('#query-run');await page.locator('#query-results pre').waitFor();
    assert.equal(await page.locator('#query-results tbody tr').count(),2);
    await page.fill('#query-editor','INSERT DATA { <urn:a> <urn:b> <urn:c> }');await page.click('#query-run');
    await page.locator('#query-results .semantic-empty').waitFor();
    console.log('Navegador: SELECT, ASK, CONSTRUCT y rechazo de UPDATE verificados');
    await page.click('#tab-graph');await page.locator('#knowledge-graph canvas').first().waitFor();
    await page.selectOption('#graph-kind','individual');await page.click('#graph-zoom-in');await page.click('#graph-fit');
    await page.evaluate(()=>{const cy=document.getElementById('knowledge-graph')._cyreg.cy;cy.nodes().filter(n=>n.data('kind')==='individual').first().emit('tap');});
    assert.ok(await page.locator('#node-detail h4').count());
    await page.selectOption('#graph-kind','');
    // Datos hostiles se conservan como texto y no crean elementos ejecutables.
    await page.locator('.concert-actions button').first().click();
    await page.fill('#concert-form input[name=nombre]','<img src=x onerror="window.xssDetected=true">');
    await page.click('#concert-submit');await page.locator('#message').filter({hasText:'guardado correctamente'}).waitFor();
    assert.equal(await page.locator('.concert-info h3 img').count(),0);
    assert.equal(await page.evaluate(()=>Boolean(window.xssDetected)),false);
    console.log('Navegador: mutación y escape de datos verificados');
    await page.locator('#semantic-status[data-state=ready]').waitFor({timeout:60000});
    await page.locator('#ontology-classes details').first().waitFor({state:'attached'});
    await page.click('#tab-reasoner');
    await fs.mkdir('.runtime/evidence',{recursive:true});
    await page.locator('#semantic-explorer').screenshot({path:'.runtime/evidence/explorer-desktop.png'});
    await page.setViewportSize({width:390,height:844});await page.click('#tab-graph');
    await page.locator('#semantic-explorer').screenshot({path:'.runtime/evidence/explorer-mobile.png'});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
    assert.deepEqual(errors,[]);
    console.log('Navegador: escritorio y móvil verificados');
  } finally {
    if(browser)await browser.close();clearTimeout(app.locals.semantic.timer);
    if(app.locals.semantic.running)await app.locals.semantic.running.catch(()=>{});
    server.closeAllConnections();await new Promise(resolve=>server.close(resolve));await fs.rm(dir,{recursive:true,force:true});
  }
});
