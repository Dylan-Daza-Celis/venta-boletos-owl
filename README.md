# Sonora

Requiere Node.js 18.17 o superior, Python 3.11 o superior y Java 11 o superior
(se recomienda un JDK LTS, Java 17 o 21). Owlready2 utiliza el HermiT incluido;
RDFLib conserva la carga de datos y las consultas SPARQL.

Comprueba Java antes de instalar:

```sh
java -version
```

Si Java no está en `PATH`, configura `JAVA_HOME` o `SONORA_JAVA_EXE` en `.env`.
`npm run setup` comprueba Java y sus dependencias sin instalar Java globalmente.

## Instalar

```sh
npm run setup
```

Instala las dependencias de Node.js y crea el entorno Python `.venv`. Si Python tiene otro nombre o ruta, configura la variable `PYTHON` antes de instalar.

## Iniciar

```sh
npm start
```

Abre http://localhost:3000/. El comando inicia Express y el servicio semántico; Ctrl+C cierra ambos.

La base existente es `data/knowledge.ttl`. Para cambiar puertos, ruta de datos o zona horaria, copia `.env.example` a `.env` y ajusta sus valores. Conserva privados ambos archivos de configuración y datos.

## Instalación nueva sin datos

Solo cuando no exista una base de conocimiento:

```sh
npm run init:demo
npm run init:admin
npm start
```

El segundo comando solicita las credenciales del primer administrador. La inicialización no sobrescribe una base existente.
