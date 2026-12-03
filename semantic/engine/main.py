"""CLI aislada: JSON por stdin/stdout, artefactos por generación y commit atómico."""
import argparse
import hashlib
import json
import os
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from rdflib import Graph, URIRef, BNode
from rdflib.namespace import RDF, RDFS, OWL
from build_graph import build, identity_key
from model import S
from query import execute
from reasoner import run_reasoner, hermit_version, java_path
from profile_check import check_profile

ROOT = Path(__file__).resolve().parents[2]

def atomic(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    if isinstance(data, str): data = data.encode('utf8')
    try:
        with temp.open('wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists(): temp.unlink()

def json_write(path, value): atomic(path, json.dumps(value, ensure_ascii=False, indent=2))

def fingerprint(source, ontology, schema, keypath):
    paths = [Path(source), Path(ontology), Path(schema), ROOT / 'requirements.txt', Path(keypath)]
    paths += sorted((p for p in (ROOT / 'semantic' / 'engine').iterdir() if p.suffix in ['.py','.java']), key=lambda p:p.name)
    digest = hashlib.sha256()
    for path in paths:
        raw = path.read_bytes(); digest.update(str(len(raw)).encode() + b':' + raw)
    return digest.hexdigest()

@contextmanager
def process_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as file:
        file.seek(0); file.write(b'0'); file.flush(); file.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error: raise RuntimeError('Ya hay una regeneración semántica en curso.') from error
        try: yield
        finally:
            file.seek(0)
            if os.name == 'nt': msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(file, fcntl.LOCK_UN)

def short(term): return str(term).removeprefix(str(S))

def expression(g, node, seen=None):
    if not isinstance(node, BNode): return short(node)
    seen = set() if seen is None else seen
    if node in seen: return '…'
    seen = seen | {node}
    for predicate, delimiter in [(OWL.intersectionOf, ' and '), (OWL.unionOf, ' or ')]:
        head = g.value(node, predicate)
        if head: return '(' + delimiter.join(expression(g, x, seen) for x in g.items(head)) + ')'
    prop = g.value(node, OWL.onProperty)
    if prop:
        for predicate, label in [(OWL.someValuesFrom, 'some'), (OWL.allValuesFrom, 'only'), (OWL.hasValue, 'value'), (OWL.cardinality, 'exactly'), (OWL.minCardinality, 'min')]:
            value = g.value(node, predicate)
            if value is not None: return f'{short(prop)} {label} {expression(g, value, seen)}'
    base = g.value(node, OWL.onDatatype)
    if base:
        head = g.value(node, OWL.withRestrictions)
        facets = [f'{short(p)} {o}' for item in g.items(head) for p,o in g.predicate_objects(item)]
        return short(base) + '[' + ', '.join(facets) + ']'
    return short(node)

def explorer(asserted, inferred):
    full = asserted + inferred
    classes = sorted(set(asserted.subjects(RDF.type, OWL.Class)) - set(asserted.subjects(RDF.type, OWL.Restriction)), key=str)
    classes = [x for x in classes if isinstance(x, URIRef) and str(x).startswith(str(S))]
    individuals = sorted(set(asserted.subjects(RDF.type, OWL.NamedIndividual)), key=str)
    def origin(triple): return 'inferred' if triple in inferred else 'asserted'
    class_rows = [{'iri': str(c), 'name': short(c), 'comment': str(asserted.value(c, RDFS.comment) or ''),
        'defined': bool(asserted.value(c, OWL.equivalentClass)),
        'parents': [{'iri': str(p), 'origin': origin((c,RDFS.subClassOf,p))} for p in full.objects(c, RDFS.subClassOf) if isinstance(p,URIRef)],
        'definitions': [expression(asserted, x) for x in asserted.objects(c,OWL.equivalentClass)],
        'restrictions': [expression(asserted,x) for x in asserted.objects(c,RDFS.subClassOf) if isinstance(x,BNode)],
        'disjoint': [short(x) for x in asserted.objects(c,OWL.disjointWith)]} for c in classes]
    properties = []
    for kind in [OWL.ObjectProperty, OWL.DatatypeProperty]:
        for p in sorted(asserted.subjects(RDF.type, kind), key=str):
            properties.append({'iri':str(p), 'name':short(p), 'kind':'object' if kind==OWL.ObjectProperty else 'data',
                'domain':[expression(asserted,x) for x in asserted.objects(p,RDFS.domain)],
                'range':[expression(asserted,x) for x in asserted.objects(p,RDFS.range)],
                'inverse':[short(x) for x in asserted.objects(p,OWL.inverseOf)], 'functional':(p,RDF.type,OWL.FunctionalProperty) in asserted})
    object_props = set(asserted.subjects(RDF.type, OWL.ObjectProperty))
    inference_rows = []
    for s,p,o in sorted(inferred, key=lambda t: tuple(map(str,t))):
        kind = 'classification' if p==RDF.type else 'hierarchy' if p==RDFS.subClassOf else 'relation'
        # Correlación con el modelo, NO justificación formal de HermiT.
        related = short(o) if p==RDF.type and asserted.value(o,OWL.equivalentClass) else short(p) + ' inverseOf' if p in object_props else 'subClassOf'
        inference_rows.append({'subject':str(s), 'predicate':str(p), 'object':str(o), 'kind':kind, 'relatedAxiom':related, 'explanationType':'referencia al modelo; no justificación formal'})
    nodes = [{'data': {'id':str(c), 'label':short(c), 'kind':'class', 'specialized':bool(asserted.value(c,OWL.equivalentClass))}} for c in classes]
    individual_rows = []
    for i in individuals:
        types = [{'iri':str(c),'origin':origin((i,RDF.type,c))} for c in full.objects(i,RDF.type) if c in classes]
        fields = [{'property':short(p),'value':str(o),'origin':origin((i,p,o))} for p,o in full.predicate_objects(i) if p!=RDF.type]
        name = str(full.value(i,S.nombre) or short(i))
        individual_rows.append({'iri':str(i),'name':name,'types':types,'properties':fields})
        nodes.append({'data':{'id':str(i),'label':name,'kind':'individual','types':[short(x['iri']) for x in types]}})
    ids = {n['data']['id'] for n in nodes}; edges=[]
    for s,p,o in full:
        if p not in object_props and p not in [RDF.type,RDFS.subClassOf]: continue
        if str(s) not in ids or str(o) not in ids: continue
        edges.append({'data':{'id':hashlib.sha256(f'{s} {p} {o}'.encode()).hexdigest(), 'source':str(s),'target':str(o),'label':short(p),'origin':origin((s,p,o))}})
    tags={}
    for c in asserted.subjects(RDF.type,S.Concierto):
        cid=str(asserted.value(c,S.id)); tags[cid]=[]
        for cls, label in [('ConciertoConVIP','Cuenta con VIP'), ('ConciertoConDisponibilidad','Con disponibilidad'), ('ConciertoAccesible','Concierto accesible')]:
            if (c,RDF.type,S[cls]) in inferred: tags[cid].append({'class':cls,'label':label})
        for t in asserted.objects(c,S.ofrece):
            for cls,label in [('BoletoEconomico','Boleto económico'), ('BoletoAgotado','Boleto agotado')]:
                if (t,RDF.type,S[cls]) in inferred and not any(x['class']==cls for x in tags[cid]): tags[cid].append({'class':cls,'label':label})
    return {'classes':class_rows,'properties':properties,'individuals':individual_rows,'inferences':inference_rows,'graph':{'nodes':nodes,'edges':edges},'concertTags':tags}

def generate(args, reason):
    out=Path(args.output); key=identity_key(args.key)
    with process_lock(out / '.engine.lock'):
        version=fingerprint(args.data,args.ontology,args.schema,args.key)
        generation=version[:16]+'-'+uuid.uuid4().hex[:10]; directory=out/'runs'/generation; directory.mkdir(parents=True)
        asserted=build(args.data,args.schema,args.ontology,key)
        asserted.serialize(directory/'asserted.ttl',format='turtle')
        asserted.serialize(directory/'knowledge-base.owl',format='xml')
        inferred=Graph(); duration=0; unsat=[]
        report={'reasoner':'HermiT','reasonerVersion':hermit_version(),'owlready2Version':__import__('owlready2').VERSION,
            'executedAt':datetime.now(timezone.utc).isoformat(),'fingerprint':version,
            'dataHash':hashlib.sha256(Path(args.data).read_bytes()).hexdigest(),'generation':generation,
            'consistent':None,'status':'built','durationSeconds':0,'errors':[],
            'warnings':['Materialización finita de consecuencias nombradas; no representa todas las consecuencias OWL posibles.',
                'La referencia de un axioma en la tabla no es una justificación formal de HermiT.']}
        started=time.perf_counter()
        try:
            report['owl2dlProfile']=check_profile(directory/'knowledge-base.owl')
            if report['owl2dlProfile']['valid'] is False: raise ValueError('El modelo no cumple OWL 2 DL: '+str(report['owl2dlProfile']['violations']))
            if reason:
                inferred,duration,unsat=run_reasoner(asserted,directory/'knowledge-base.owl')
                report.update(consistent=True,status='ready',durationSeconds=round(duration,6))
        except Exception as error:
            report.update(consistent=False if error.__class__.__name__=='OwlReadyInconsistentOntologyError' else None,
                status='error',durationSeconds=round(time.perf_counter()-started,6), errors=[{'type':type(error).__name__,'message':str(error) or 'HermiT detectó una ontología inconsistente.'}])
            json_write(directory/'reasoning-report.json',report); json_write(out/'latest-error.json',report)
            raise
        complete=asserted+inferred
        report.update(classes=len(set(asserted.subjects(RDF.type,OWL.Class)) & set(x for x in asserted.subjects() if isinstance(x,URIRef))),
            individuals=len(set(asserted.subjects(RDF.type,OWL.NamedIndividual))), objectProperties=len(set(asserted.subjects(RDF.type,OWL.ObjectProperty))),
            dataProperties=len(set(asserted.subjects(RDF.type,OWL.DatatypeProperty))),assertedTriples=len(asserted),
            inferredTriples=len(inferred),fullTriples=len(complete),unsatisfiableClasses=unsat,
            materialization='Tipos nombrados y ancestros, relaciones de objeto y jerarquía nombrada del mundo razonado.',
            technicalAssertedTriples=sum(1 for _,p,_ in asserted if str(p).startswith(('http://www.w3.org/2002/07/owl#','http://www.w3.org/1999/02/22-rdf-syntax-ns#','http://www.w3.org/2000/01/rdf-schema#'))))
        view=explorer(asserted,inferred)
        report['userInferences']=sum(x['kind']!='hierarchy' for x in view['inferences'])
        inferred.serialize(directory/'inferred.ttl',format='turtle'); complete.serialize(directory/'full.ttl',format='turtle')
        asserted.serialize(directory/'conciertos.rdf',format='xml')
        json_write(directory/'inferences.json',view['inferences']); json_write(directory/'explorer.json',view); json_write(directory/'reasoning-report.json',report)
        # Los espejos facilitan la apertura manual. La API lee exclusivamente el snapshot del puntero.
        for name in ['asserted.ttl','inferred.ttl','full.ttl','knowledge-base.owl','inferences.json','reasoning-report.json']:
            atomic(out/name,(directory/name).read_bytes())
        if out.resolve()==(ROOT/'semantic/generated').resolve(): atomic(ROOT/'semantic/conciertos.rdf',(directory/'conciertos.rdf').read_bytes())
        json_write(out/'current.json',{'generation':generation,'fingerprint':version,'status':report['status']})
        return report

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('command',choices=['build','reason','check','query','validate'])
    parser.add_argument('--data',default=str(ROOT/'data/database.xml')); parser.add_argument('--schema',default=str(ROOT/'schema/database.xsd'))
    parser.add_argument('--ontology',default=str(ROOT/'semantic/sonora.owl')); parser.add_argument('--output',default=str(ROOT/'semantic/generated'))
    parser.add_argument('--key',default=str(ROOT/'data/.identity-key')); parser.add_argument('--snapshot')
    args=parser.parse_args()
    if args.command=='validate':
        from build_graph import load_xml
        load_xml(args.data,args.schema); return {'valid':True}
    if args.command=='check':
        import subprocess
        from importlib.metadata import version
        java=java_path(); result=subprocess.run([java,'-version'],capture_output=True,text=True,timeout=10)
        if result.returncode: raise RuntimeError(result.stderr)
        return {'java':result.stderr.strip(), 'dependencies':{n:version(n) for n in ['rdflib','owlready2','lxml','pyparsing']},
            'reasoner':'HermiT','reasonerVersion':hermit_version(), 'owl2dlProfile':check_profile(args.ontology)}
    if args.command=='query':
        request=json.load(sys.stdin); graphname=request.get('graph','full')
        if graphname not in ['asserted','inferred','full']: raise ValueError('Grafo desconocido.')
        if not args.snapshot: raise ValueError('Snapshot obligatorio.')
        graph=Graph().parse(Path(args.snapshot)/(graphname+'.ttl'),format='turtle')
        # Defensa adicional: ninguna operación de red durante evaluación SPARQL.
        import socket
        def blocked(*a,**kw): raise PermissionError('Acceso externo deshabilitado en el proceso SPARQL.')
        socket.create_connection=blocked; socket.socket.connect=blocked
        return execute(graph,request.get('query'))
    return generate(args,args.command=='reason')

if __name__=='__main__':
    try:
        result=main(); print(json.dumps(result,ensure_ascii=False))
    except Exception as error:
        print(json.dumps({'error':{'code':type(error).__name__,'message':str(error) or 'Ontología inconsistente.'}},ensure_ascii=False)); sys.exit(1)
