# Sonora

Requiere Node.js 18.17 o superior y Python 3.11 o superior. Ejecuta los comandos desde la raíz del proyecto.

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
