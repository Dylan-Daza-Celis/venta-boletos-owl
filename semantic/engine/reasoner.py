"""HermiT real, contexto aislado y materialización explícita de consecuencias nombradas."""
import os
import shutil
import time
import zipfile
import subprocess
from pathlib import Path
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS, OWL
import owlready2 as ow
from model import S

def java_path():
    choices = [os.environ.get('JAVA_EXE'), str(Path(os.environ.get('JAVA_HOME', '')) / 'bin' / ('java.exe' if os.name == 'nt' else 'java'))]
    choices += [str(x) for x in (Path(__file__).resolve().parents[2] / '.runtime' / 'java').glob('*/bin/java*') if x.name in ['java', 'java.exe']]
    choices += [shutil.which('java')]
    for choice in choices:
        if choice and Path(choice).is_file(): return str(Path(choice).resolve())
    raise RuntimeError('Java no disponible. Ejecuta npm run setup o configura JAVA_HOME/JAVA_EXE.')

def hermit_version():
    jar = Path(ow.__file__).parent / 'hermit' / 'HermiT.jar'
    try:
        with zipfile.ZipFile(jar) as z:
            manifest = z.read('META-INF/MANIFEST.MF').decode()
            return next((x.split(': ', 1)[1].strip() for x in manifest.splitlines() if x.startswith(('Implementation-Version:', 'Bundle-Version:'))), 'no declarada en JAR')
    except Exception: return 'no disponible'

def run_reasoner(asserted: Graph, knowledge_base: Path):
    ow.JAVA_EXE = java_path()
    world = ow.World()
    try:
        with knowledge_base.open('rb') as source:
            ontology = world.get_ontology('http://sonora.local/conciertos').load(fileobj=source)
        started = time.perf_counter()
        # No se ignoran datatypes desconocidos ni se cambia de razonador ante fallos.
        original_check_output = subprocess.check_output
        def bounded_output(*args, **kwargs):
            kwargs['timeout'] = 90
            if os.name == 'nt': kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
            output = original_check_output(*args, **kwargs)
            (knowledge_base.parent / 'hermit-output.txt').write_bytes(output)
            return output
        # Owlready2 no expone timeout. Este proceso aislado limita su única llamada Java.
        subprocess.check_output = bounded_output
        try: ow.sync_reasoner(world, infer_property_values=True, debug=1)
        finally: subprocess.check_output = original_check_output
        elapsed = time.perf_counter() - started
        unsatisfiable = [c.iri for c in world.inconsistent_classes() if c != ow.Nothing]
        inferred = Graph(); inferred.bind('s', S)
        individuals = list(world.individuals())
        # INDIRECT_is_a recupera también ancestros de las clases clasificadas por HermiT.
        for individual in individuals:
            for cls in individual.INDIRECT_is_a:
                if isinstance(cls, ow.ThingClass) and cls.iri.startswith(str(S)):
                    inferred.add((URIRef(individual.iri), RDF.type, URIRef(cls.iri)))
        # Los accessors de Owlready2 incluyen relaciones inversas del mundo razonado.
        # No hay tabla manual de inversas ni reglas de negocio que clasifiquen individuos.
        for prop in world.object_properties():
            for subject in individuals:
                for target in prop[subject]:
                    if hasattr(target, 'iri'):
                        inferred.add((URIRef(subject.iri), URIRef(prop.iri), URIRef(target.iri)))
        for cls in world.classes():
            if not cls.iri.startswith(str(S)): continue
            for parent in cls.ancestors():
                if isinstance(parent, ow.ThingClass) and parent != cls and parent.iri.startswith(str(S)):
                    inferred.add((URIRef(cls.iri), RDFS.subClassOf, URIRef(parent.iri)))
        # Diferencia por pertenencia, evitando renombrar blank nodes de la TBox.
        for triple in list(inferred):
            if triple in asserted: inferred.remove(triple)
        return inferred, elapsed, unsatisfiable
    finally:
        world.close()
