# Sonora · Web Semántica

Sonora conserva su catálogo, sesiones, perfiles, administración e imágenes, con una base RDF privada y consultas SPARQL 1.1. Express atiende la aplicación y FastAPI administra las transacciones y el razonamiento OWL 2 RL + RDFS. XML se utiliza exclusivamente en la migración independiente.

## Instalación y ejecución

Requiere Node.js 18.17 o superior y Python 3.11 o superior. Ejecuta los comandos desde la raíz del repositorio en Windows 11 o Linux:

```sh
npm run setup
```

El instalador ejecuta `npm ci`, crea `.venv` e instala `requirements.lock.txt`. Si Python tiene otro nombre, configura la variable `PYTHON` antes de ejecutar el instalador.

Para **migrar un XML local existente**:

```sh
npm run migrate
npm start
```

Para **un clon limpio con datos sintéticos**:

```sh
npm run init:demo
npm run init:admin
npm start
```

`init:admin` pide el nombre y una contraseña de al menos 12 caracteres sin mostrarla. Solo crea el primer administrador y no utiliza credenciales predeterminadas. Completa su perfil desde la aplicación; los siguientes administradores se registran desde una sesión autorizada. En una base migrada se conservan las cuentas y los hashes scrypt existentes.

Aplicación: **http://localhost:3000/**. Módulo académico, con sesión de administrador: **http://localhost:3000/semantica.html**.

`npm start` crea una clave interna efímera cuando no está configurada, inicia Python en `127.0.0.1:8001`, espera su health check autenticado y después inicia Express. Ctrl+C cierra ambos servicios. No inicializa ni sobrescribe datos. Puedes copiar `.env.example` a `.env` para configurar puertos, rutas o una clave interna persistente. Nunca publiques `.env`.

## Verificación

```sh
npm test
npm run test:integration
npm run ontology
```

Las pruebas modifican únicamente bases temporales. Una comprobación adicional lee el XML y Turtle locales para comparar identificadores, hashes e inventario; se omite en un clon sin datos privados. El módulo permite ejecutar las 15 preguntas de competencia, una consola de lectura aislada y seis comparaciones reales entre grafos.

La prueba de navegador es opcional en un clon limpio. Para ejecutarla con Chrome o Edge instalado:

```sh
node scripts/python.js -m pip install -r requirements-dev.txt
npm test -- tests/test_browser.py
```

En este entorno se ejecutaron **40 pruebas y todas pasaron**, incluido Chrome en escritorio y ancho móvil. Los comandos y resultados se registran en [evidencias de validación](docs/evidencias-validacion.md).

Para regenerar evidencias académicas, detén la aplicación y ejecuta:

```sh
node scripts/python.js scripts/collect_evidence.py
```

## Arquitectura y archivos

```mermaid
flowchart LR
  UI[HTML / CSS / JavaScript Sonora] --> E[Express :3000\nSesiones y validación de formularios]
  E -->|localhost + token interno| P[FastAPI :8001\nRepositorio SPARQL y transacciones]
  T[semantic/sonora.owl · TBox] --> P
  A[data/knowledge.ttl · ABox privada] <--> P
  P --> R[RDFLib + owlrl\nCierre OWL 2 RL + RDFS]
  R --> Q[Grafo inferido en memoria]
  Q --> P
  P --> S[Proyección académica autorizada]
```

- `server.js`, `src/app.js`: rutas REST existentes, sesiones y gestión de imágenes.
- `src/semantic-client.js`: cliente del servicio interno autenticado.
- `semantic/sonora.owl`: modelo canónico RDF/XML, compatible sintácticamente con Protégé.
- `semantic/conciertos.rdf`: exportación del mismo modelo, con declaraciones formales RDFS.
- `semantic/service/`: persistencia RDF, transacciones, razonador, validación, consultas y módulo académico.
- `semantic/queries/`: consultas operativas y preguntas de competencia en archivos `.rq`.
- `scripts/`: instalación, arranque, migración, inicialización y generación de evidencias.
- `data/seed/demo.ttl`: datos públicos sintéticos sin contraseñas.
- `public/semantica.*`: explorador, preguntas, consola, razonamiento y descargas.
- `tests/`: validación ontológica, migración, inferencia, consultas, integridad y API completa.

La documentación detallada está en [diseño ontológico](docs/diseno-ontologico.md), [arquitectura](docs/arquitectura-semantica.md), [migración](docs/migracion.md), [preguntas de competencia](docs/preguntas-competencia.md), [Protégé](docs/protege.md) y [evidencias](docs/evidencias-validacion.md).

## Datos privados y limitaciones

`data/knowledge.ttl`, el XML original, respaldos, `.env`, logs, instalaciones y temporales están excluidos de Git. Express solo sirve `public/`. Las exportaciones aplican una lista positiva de entidades y propiedades; los usuarios y compras de la proyección académica se anonimizan con HMAC y una clave efímera por proceso. La consola nunca recibe el grafo privado. Los roles administrativos se comprueban sobre hechos explícitos, sin inferencia.

El historial anterior del repositorio contenía información privada y dependencias. Esta implementación retira esos archivos del seguimiento nuevo y conserva la instalación local; **no reescribe el historial remoto**. Es necesario revisar la exposición anterior y rotar las credenciales afectadas.

OWL funciona bajo mundo abierto y no reemplaza las validaciones cerradas de inventario, referencias o formularios. OWL-RL cubre un perfil de OWL 2; no es un razonador completo de OWL 2 DL. Se ejecuta un único proceso escritor y se persisten solo los hechos explícitos, mediante reemplazo atómico. Cada modificación recalcula las inferencias; el costo crece con el grafo.

Los ingresos se calculan con **precios actuales**, conservando el comportamiento anterior: no se inventan precios históricos. La validación visual en Protégé y la compatibilidad de ejecución en Linux deben distinguirse de las comprobaciones automatizadas realizadas en Windows; consulta las evidencias.
