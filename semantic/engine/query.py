"""SPARQL 1.1 local, de lectura, con inspección del árbol y límites de salida."""
import time
from itertools import islice
from rdflib import Graph, URIRef, Literal
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.algebra import translateQuery
from rdflib.plugins.sparql.parserutils import CompValue
from pyparsing import ParseResults

MAX_QUERY_BYTES = 16000
MAX_RESULTS = 500

def walk(node):
    if isinstance(node, CompValue):
        yield node
        for child in node.values(): yield from walk(child)
    elif isinstance(node, (list, tuple, ParseResults)):
        for child in node: yield from walk(child)
    elif isinstance(node, dict):
        for child in node.values(): yield from walk(child)

def safe_query(text):
    if not isinstance(text, str) or len(text.encode('utf8')) > MAX_QUERY_BYTES:
        raise ValueError('Consulta vacía, inválida o mayor de 16000 bytes.')
    parsed = parseQuery(text)  # UPDATE no pertenece a esta gramática.
    if parsed[1].name not in ['SelectQuery', 'AskQuery', 'ConstructQuery']:
        raise ValueError('Solo se admiten SELECT, ASK y CONSTRUCT.')
    for node in walk(parsed):
        if node.name in ['ServiceGraphPattern', 'DatasetClause']:
            raise ValueError('SERVICE y FROM/FROM NAMED están deshabilitados.')
        if node.name == 'Function':
            raise ValueError('Las funciones de extensión están deshabilitadas.')
    return translateQuery(parsed)

def term(value):
    if value is None: return None
    result = {'type': 'uri' if isinstance(value, URIRef) else 'literal' if isinstance(value, Literal) else 'bnode', 'value': str(value)}
    if isinstance(value, Literal):
        if value.datatype: result['datatype'] = str(value.datatype)
        if value.language: result['language'] = value.language
    return result

def execute(graph, text):
    query = safe_query(text)
    started = time.perf_counter(); answer = graph.query(query)
    result = {'type': answer.type}
    if answer.type == 'ASK': result.update(boolean=bool(answer.askAnswer), count=1, truncated=False)
    elif answer.type == 'SELECT':
        variables = [str(v) for v in answer.vars]
        rows = list(islice(answer, MAX_RESULTS + 1))
        result.update(variables=variables, rows=[{v: term(row[i]) for i, v in enumerate(variables)} for row in rows[:MAX_RESULTS]], count=min(len(rows), MAX_RESULTS), truncated=len(rows) > MAX_RESULTS)
    else:
        triples = list(islice(answer.graph, MAX_RESULTS + 1)); clipped = Graph()
        for triple in triples[:MAX_RESULTS]: clipped.add(triple)
        result.update(triples=[{'subject': term(s), 'predicate': term(p), 'object': term(o)} for s,p,o in triples[:MAX_RESULTS]], turtle=clipped.serialize(format='turtle'), count=min(len(triples), MAX_RESULTS), truncated=len(triples)>MAX_RESULTS)
    result['durationMs'] = round((time.perf_counter() - started) * 1000, 3)
    return result
