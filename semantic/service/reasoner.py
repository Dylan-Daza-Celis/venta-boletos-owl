import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import owlready2
from rdflib import BNode, Literal, OWL, RDF, RDFS, URIRef, XSD
from owlready2 import (
    OwlReadyInconsistentOntologyError,
    OwlReadyJavaError,
    World,
    sync_reasoner,
)

from .vocabulary import S, graph


def _hierarchy(graph, relation, equivalent):
    parents = {}
    for child, parent in graph.subject_objects(relation):
        if isinstance(child, URIRef) and isinstance(parent, URIRef):
            parents.setdefault(child, set()).add(parent)
    for left, right in graph.subject_objects(equivalent):
        if isinstance(left, URIRef) and isinstance(right, URIRef):
            parents.setdefault(left, set()).add(right)
            parents.setdefault(right, set()).add(left)

    def ancestors(entity):
        result = set()
        pending = list(parents.get(entity, ()))
        while pending:
            parent = pending.pop()
            if parent not in result:
                result.add(parent)
                pending.extend(parents.get(parent, ()))
        return result

    return ancestors


def _materialize_hierarchies(inferred):
    superclasses = _hierarchy(inferred, RDFS.subClassOf, OWL.equivalentClass)
    for subject, _, class_ in list(inferred.triples((None, RDF.type, None))):
        for parent in superclasses(class_):
            inferred.add((subject, RDF.type, parent))

    superproperties = _hierarchy(inferred, RDFS.subPropertyOf, OWL.equivalentProperty)
    for subject, predicate, value in list(inferred):
        for parent in superproperties(predicate):
            inferred.add((subject, parent, value))


@lru_cache(maxsize=1)
def configure_java():
    configured = os.getenv("SONORA_JAVA_EXE")
    java_home = os.getenv("JAVA_HOME")
    if configured:
        executable = Path(configured).expanduser()
    elif java_home:
        executable = Path(java_home).expanduser() / "bin" / (
            "java.exe" if os.name == "nt" else "java"
        )
    else:
        located = shutil.which("java")
        executable = Path(located) if located else None

    if executable is None or not executable.is_file():
        raise RuntimeError(
            "HermiT requiere Java 11 o superior. Instala un JDK LTS "
            "(recomendado: Java 17 o 21) y configura PATH, JAVA_HOME "
            "o SONORA_JAVA_EXE."
        )

    try:
        result = subprocess.run(
            [str(executable), "-version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"No se pudo comprobar Java en {executable}: {error}") from error

    version_output = (result.stdout + result.stderr).strip()
    if result.returncode:
        raise RuntimeError(
            f"Java no pudo ejecutarse desde {executable}: {version_output}"
        )

    match = re.search(r'"?(\d+)(?:\.(\d+))?', version_output)
    if not match:
        raise RuntimeError(f"No se pudo identificar la versión de Java: {version_output}")
    major = int(match.group(1))
    if major == 1 and match.group(2):
        major = int(match.group(2))
    if major < 11:
        raise RuntimeError(
            f"HermiT requiere Java 11 o superior; se encontró Java {major}."
        )

    owlready2.JAVA_EXE = str(executable)
    return executable, version_output.splitlines()[0]


def expand(ontology, data):
    explicit = graph()
    for source in (ontology, data):
        for triple in source:
            explicit.add(triple)

    # Keep HermiT's datatype workaround confined to this staging graph.
    unsupported_datatypes = {XSD.date, XSD.time, XSD.dateTime}
    reasoner_input = graph()
    for subject, predicate, value in explicit:
        if isinstance(value, Literal) and value.datatype in unsupported_datatypes:
            value = Literal(str(value), datatype=XSD.string)
        elif value in unsupported_datatypes:
            value = XSD.string
        reasoner_input.add((subject, predicate, value))

    configure_java()

    world = World()
    try:
        onto = world.get_ontology(str(S))
        owl_graph = world.as_rdflib_graph()
        with onto:
            owl_graph.parse(
                data=reasoner_input.serialize(format="xml", encoding="utf-8"),
                format="xml",
            )

        started = perf_counter()
        try:
            sync_reasoner(world, infer_property_values=True, debug=0)
        except OwlReadyInconsistentOntologyError as error:
            raise RuntimeError("HermiT detectó una ontología inconsistente.") from error
        except OwlReadyJavaError as error:
            raise RuntimeError(f"HermiT no pudo ejecutarse mediante Java: {error}") from error
        elapsed = round((perf_counter() - started) * 1000, 3)

        inferred = graph()
        inferred += explicit
        reasoner_input_triples = set(reasoner_input)
        unsupported_ranges = {
            prop: datatype
            for prop, datatype in ontology.subject_objects(RDFS.range)
            if datatype in unsupported_datatypes
        }
        for subject, predicate, value in owl_graph:
            if (subject, predicate, value) in reasoner_input_triples:
                continue
            if (
                isinstance(subject, BNode)
                or isinstance(predicate, BNode)
                or isinstance(value, BNode)
                or (predicate == RDF.type and value == OWL.Ontology)
            ):
                continue
            original_datatype = unsupported_ranges.get(predicate)
            if (
                isinstance(value, Literal)
                and value.datatype == XSD.string
                and original_datatype
            ):
                value = Literal(str(value), datatype=original_datatype)
            inferred.add((subject, predicate, value))
        _materialize_hierarchies(inferred)
        delta = inferred - explicit
        return explicit, inferred, delta, elapsed
    finally:
        world.close()


if __name__ == "__main__":
    if sys.argv[1:] != ["--check-java"]:
        raise SystemExit("Uso: python -m semantic.service.reasoner --check-java")
    try:
        executable, version = configure_java()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from error
    print(f"Java disponible: {version} ({executable})")
