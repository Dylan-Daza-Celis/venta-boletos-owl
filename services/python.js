const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
function pythonPath() {
  return process.env.SONORA_PYTHON || path.join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
}
function runPython(args, input, timeout = 15000) {
  return new Promise((resolve, reject) => {
    if (!fs.existsSync(pythonPath()) && !process.env.SONORA_PYTHON) return reject(new Error('Falta Python local. Ejecuta npm run setup o configura SONORA_PYTHON.'));
    const child = spawn(pythonPath(), args, { cwd: root, shell: false, windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
    let stdout = '', stderr = '', settled = false;
    const finish = (error, result) => { if (settled) return; settled = true; clearTimeout(timer); error ? reject(error) : resolve(result); };
    const kill = () => {
      if (process.platform === 'win32') spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' }).on('error', () => child.kill());
      else child.kill('SIGKILL');
    };
    const timer = setTimeout(() => { kill(); finish(new Error(`Tiempo máximo del proceso Python excedido (${timeout} ms).`)); }, timeout);
    child.stdout.on('data', chunk => { stdout += chunk; if (stdout.length > 8 * 1024 * 1024) { kill(); finish(new Error('Salida del motor demasiado grande.')); } });
    child.stderr.on('data', chunk => { stderr = (stderr + chunk).slice(-64000); });
    child.on('error', error => finish(error));
    child.on('close', (code, signal) => {
      if(!stdout.trim()) return finish(new Error(`El proceso Python terminó sin JSON (código ${code}, señal ${signal || 'ninguna'}). ${stderr}`));
      try {
        const result = JSON.parse(stdout);
        if (code !== 0) { const error = new Error(result.error?.message || stderr || `Python terminó con código ${code}.`); error.code = result.error?.code; return finish(error); }
        finish(null, result);
      } catch (error) { finish(new Error(`Respuesta inválida del motor Python: ${stderr || stdout || error.message}`)); }
    });
    child.stdin.on('error', () => {});
    child.stdin.end(input === undefined ? '' : JSON.stringify(input));
  });
}
module.exports = { runPython, pythonPath, root };
