const $ = id => document.getElementById(id);
let questions = [];
const short = value => typeof value === 'string' ? value.replaceAll('http://sonora.local/conciertos#', 's:') : String(value ?? '');
async function api(path, options) {
  const response = await fetch('/api/semantica' + path, { cache: 'no-store', ...options });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'No se pudo completar la consulta.');
  return data;
}
function table(target, rows, columns) {
  const box = $(target); box.replaceChildren();
  if (!rows.length) { box.textContent = 'Sin resultados en este grafo.'; return; }
  columns ||= [...new Set(rows.flatMap(row => Object.keys(row)))];
  const grid = document.createElement('table');
  const head = document.createElement('thead'); const tr = document.createElement('tr');
  for (const col of columns) { const th = document.createElement('th'); th.textContent = col; tr.append(th); }
  head.append(tr); grid.append(head);
  const body = document.createElement('tbody');
  for (const row of rows) {
    const tr = document.createElement('tr');
    for (const col of columns) { const td = document.createElement('td'); td.textContent = short(row[col]); tr.append(td); }
    body.append(tr);
  }
  grid.append(body); box.append(grid);
}
function renderResult(target, result, status) {
  table(target, result.rows, result.columns);
  if (status) $(status).textContent = `${result.count} resultado(s) · ${result.elapsedMs} ms${result.truncated ? ' · Se muestran los primeros 200 resultados.' : ''}`;
}
async function busy(form, status, action) {
  const button = form.querySelector('button[type=submit]'); button.disabled = true;
  $(status).classList.remove('error'); $(status).textContent = 'Ejecutando…';
  try { await action(); } catch (error) { $(status).textContent = error.message; $(status).classList.add('error'); }
  finally { button.disabled = false; }
}
function selectQuestion() {
  const item = questions[$('question').selectedIndex];
  if (!item) return;
  $('question-source').textContent = item.consulta;
  $('question-context').textContent = `${item.conceptos} · ${item.propiedades}${item.requiereRazonamiento ? ' · Requiere inferencias.' : ''}`;
}
$('question').addEventListener('change', selectQuestion);
$('question-form').addEventListener('submit', event => {
  event.preventDefault();
  busy(event.currentTarget, 'question-status', async () => {
    const params = new URLSearchParams(new FormData($('question-form')));
    renderResult('question-results', await api(`/questions/${$('question').value}?${params}`), 'question-status');
  });
});
$('console-form').addEventListener('submit', event => {
  event.preventDefault();
  busy(event.currentTarget, 'console-status', async () => {
    const result = await api('/query', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: $('console-query').value, inferred: $('console-graph').value === 'true' }) });
    renderResult('console-results', result, 'console-status');
  });
});
$('demo-form').addEventListener('submit', event => {
  event.preventDefault();
  busy(event.currentTarget, 'demo-status', async () => {
    const result = await api(`/demo/${$('demo').value}`);
    renderResult('demo-before', result.sinRazonamiento);
    renderResult('demo-after', result.conRazonamiento);
    table('demo-difference', result.diferencia); table('demo-triples', result.tripletas);
    $('demo-axioms').textContent = result.axiomas;
    $('demo-status').textContent = `${result.sinRazonamiento.count} resultado(s) sin inferencias · ${result.conRazonamiento.count} con inferencias · ${result.diferencia.length} nuevos.`;
  });
});
(async () => {
  try {
    const [stats, explorer, list] = await Promise.all([api('/summary'), api('/explorer'), api('/questions')]);
    const labels = { clases: 'Clases', propiedadesObjeto: 'Propiedades de objeto', propiedadesDatos: 'Propiedades de datos',
      individuos: 'Individuos del dominio', tripletasABox: 'Hechos ABox', tripletasTBox: 'Axiomas TBox',
      tripletasExplicitas: 'Tripletas explícitas', tripletasInferidas: 'Tripletas nuevas inferidas',
      inferenciasDominio: 'Inferencias del dominio', inferenciasAuxiliares: 'Tripletas auxiliares del motor' };
    for (const [key, label] of Object.entries(labels)) {
      const card = document.createElement('div'); card.className = 'stat'; card.textContent = label;
      const number = document.createElement('strong'); number.textContent = stats[key].toLocaleString('es-MX'); card.append(number); $('stats').append(card);
    }
    $('reasoner-status').textContent = `${stats.razonador} · Última ejecución: ${stats.estado} · ${stats.tiempoMs} ms`;
    table('hierarchy', explorer.jerarquia); table('properties', explorer.propiedades);
    table('restrictions', explorer.restricciones); table('individuals', explorer.individuos);
    questions = list;
    for (const item of questions) { const option = document.createElement('option'); option.value = item.id; option.textContent = `${item.id.toUpperCase()}. ${item.pregunta}`; $('question').append(option); }
    selectQuestion(); $('page-status').textContent = 'Base de conocimiento lista. Las consultas se ejecutan sobre los datos actuales.';
  } catch (error) { $('page-status').textContent = error.message; $('page-status').classList.add('error'); }
})();
