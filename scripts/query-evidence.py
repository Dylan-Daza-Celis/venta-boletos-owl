"""Registra resultados efectivamente evaluados sobre la última generación local."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'semantic/engine'))
from rdflib import Graph
from query import execute

pointer=json.loads((ROOT/'semantic/generated/current.json').read_text(encoding='utf8'))
folder=ROOT/'semantic/generated/runs'/pointer['generation']
report=json.loads((folder/'reasoning-report.json').read_text(encoding='utf8'))
if report['status']!='ready':raise RuntimeError('Primero ejecuta semantic:reason.')
graphs={name:Graph().parse(folder/(name+'.ttl'),format='turtle') for name in ['asserted','inferred','full']}
catalog=json.loads((ROOT/'semantic/queries/catalog.json').read_text(encoding='utf8'))
lines=['# Preguntas de competencia y resultados SPARQL','',
    'Las consultas siguientes se ejecutaron con RDFLib sobre los datos reales, sin reformularlas entre grafos. Los conteos corresponden a resultados SELECT, a tripletas CONSTRUCT y a una respuesta booleana en ASK. Un agregado puede producir una fila aunque sus datos de entrada estén vacíos.','',
    f"Ejecución del razonador: `{report['executedAt']}`. HermiT `{report['reasonerVersion']}`. Datos SHA-256: `{report['dataHash']}`.",'',
    'El grafo explícito contiene TBox y ABox; el inferido contiene únicamente nuevas consecuencias, por lo que no incluye automáticamente nombres, precios u otros literales explícitos. El completo une ambos. Las clases definidas no se afirman en la transformación.','',
    '| Pregunta | Explícito | Inferencias | Completo |','|---|---:|---:|---:|']
results=[]
for item in catalog:
    text=(ROOT/'semantic/queries'/(item['id']+'.rq')).read_text(encoding='utf8')
    answers={name:execute(g,text) for name,g in graphs.items()}
    results.append((item,text,answers))
    def count(answer):return str(answer['boolean']).lower() if answer['type']=='ASK' else str(answer['count'])
    lines.append('| '+item['id']+' | '+' | '.join(count(answers[n]) for n in graphs)+' |')
lines += ['', '## Interpretación de los datos originales', '',
    'Hay tres conciertos y seis ofertas. Los tres conciertos tienen VIP y disponibilidad; YEM y Los Guapos satisfacen ConciertoAccesible. Tres ofertas son económicas: General de YEM (1000 MXN) y ambas de Los Guapos (67 MXN). No hay ofertas agotadas. La compra original suma dos entradas VIP de YEM; su compra y comprador se clasifican mediante los axiomas encadenados. No se ha vuelto a descontar esa compra durante la migración.', '',
    'PC04 fija GNP como ejemplo de parámetro: se puede editar el literal de recinto en el editor. PC14 usa OPTIONAL y COALESCE para conservar conciertos con cero ventas registradas. Los importes son precios actuales de ofertas, no ingresos históricos. PC21 expresa ausencia en este snapshot mediante MINUS, no negación lógica bajo mundo abierto.', '',
    '## Consultas ejecutables', '']
for item,text,answers in results:
    answer=answers['full'];lines += [f"### {item['id']}. {item['title']}",'',f"Archivo: `semantic/queries/{item['id']}.rq`. Grafo principal: completo razonado.",'','```sparql',text.strip(),'```','']
    if answer['type']=='ASK':lines += ['Resultado real: `'+str(answer['boolean']).lower()+'`.','']
    elif answer['type']=='SELECT':
        if answer['rows']:
            columns=answer['variables'];lines += ['| '+' | '.join(columns)+' |','|'+'|'.join('---' for _ in columns)+'|']
            for row in answer['rows'][:5]:
                vals=[(row[c]['value'].replace('http://sonora.local/conciertos#','s:') if row[c] else '—').replace('|','\\|') for c in columns]
                lines += ['| '+' | '.join(vals)+' |']
            if len(answer['rows'])>5:lines += [f"Primeras cinco filas de {answer['count']}."]
            lines += ['']
        else:lines += ['Resultado real: ninguna fila.','']
    else:lines += [f"Resultado real: {answer['count']} tripletas.",'','```turtle',answer['turtle'].strip(),'```','']
lines += ['## Cobertura de SPARQL 1.1','',
    '| Construcción | Ejemplo |','|---|---|','| SELECT, DISTINCT, WHERE, ORDER BY | PC01 |','| FILTER | PC04 |','| OPTIONAL, SUM, GROUP BY | PC14 |','| AVG | PC15 |','| COUNT, MIN, MAX, HAVING, LIMIT | PC19 |','| UNION, BIND | PC20 |','| MINUS | PC21 |','| Rutas de propiedades y subconsulta | PC22 |','| ASK | PC23 |','| CONSTRUCT | PC24 |','',
    'La prueba automatizada evalúa las 24 consultas con resultados esperados sobre `tests/fixture.xml`; no se limita a comprobar que la sintaxis sea válida. PC11 también se ejecuta sobre los tres grafos y muestra 0/1/1 en ese conjunto controlado. La API limita salidas y bloquea operaciones de actualización, federación y cargas externas mediante el árbol sintáctico y aislamiento de red.','',
    'Para regenerar esta evidencia después de cambiar datos: `npm run semantic:reason`, seguido de `.\\.venv\\Scripts\\python.exe scripts/query-evidence.py`.']
(ROOT/'docs/CONSULTAS_SPARQL.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(json.dumps({'queries':len(results),'dataHash':report['dataHash'],'report':'docs/CONSULTAS_SPARQL.md'}))
