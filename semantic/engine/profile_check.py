"""Verificador formal OWL 2 DL de OWLAPI (JAR incluido en Owlready2)."""
import os
import shutil
import subprocess
import hashlib
import tempfile
import uuid
from pathlib import Path
import owlready2

def check_profile(ontology):
    root=Path(__file__).resolve().parents[2]
    candidates=[os.environ.get('JAVA_HOME'),*(str(p) for p in (root/'.runtime/java').glob('*'))]
    javac=shutil.which('javac')
    if javac:candidates.insert(0,str(Path(javac).resolve().parents[1]))
    for home in candidates:
        if not home:continue
        binary=Path(home)/'bin'; compiler=binary/('javac.exe' if os.name=='nt' else 'javac')
        java=binary/('java.exe' if os.name=='nt' else 'java')
        if not compiler.is_file() or not java.is_file():continue
        jar=Path(owlready2.__file__).parent/'hermit/HermiT.jar'
        source=Path(__file__).with_name('ProfileCheck.java')
        stamp=hashlib.sha256(b'portable-cache-v2'+source.read_bytes()+str(jar.stat().st_size).encode()).hexdigest()[:16]
        cache=root/'.runtime/owlapi-profile'/stamp;cache.mkdir(parents=True,exist_ok=True)
        flags={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
        if not (cache/'ProfileCheck.class').is_file():
            with tempfile.TemporaryDirectory(dir=cache) as temporary:
                compiled=subprocess.run([str(compiler),'-encoding','UTF-8','-cp',str(jar),'-d',temporary,str(source)],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=30,**flags)
                if compiled.returncode:raise RuntimeError('No se pudo compilar el verificador OWLAPI: '+compiled.stderr)
                # Crear el destino en cache hace que herede los permisos del proyecto.
                # Moverlo directamente conservaría el ACL privado de TemporaryDirectory
                # y otro usuario/contexto de ejecución no podría abrir la clase en Windows.
                staged=cache/('ProfileCheck.'+uuid.uuid4().hex+'.tmp')
                staged.write_bytes((Path(temporary)/'ProfileCheck.class').read_bytes())
                os.replace(staged,cache/'ProfileCheck.class')
        result=subprocess.run([str(java),'-cp',str(cache)+os.pathsep+str(jar),'ProfileCheck',str(Path(ontology).resolve())],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=15,**flags)
        if result.returncode not in [0,2] or not result.stdout.startswith(('OWL2DL_OK','OWL2DL_INVALID')):
            raise RuntimeError('No se pudo ejecutar OWLAPI: '+result.stderr+result.stdout)
        return {'checker':'OWLAPI OWL2DLProfile (incluido en HermiT.jar)','checked':True,'valid':result.returncode==0,'violations':result.stdout.splitlines()[1:]}
    return {'checker':'OWLAPI OWL2DLProfile','checked':False,'valid':None,'violations':[], 'message':'No hay JDK con compilador; instala JDK 17 para la verificación formal. HermiT sí comprueba consistencia.'}
