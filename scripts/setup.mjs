// Preparación y arranque simplificados. Uso: node scripts/setup.mjs <local|docker-up|docker-down|docker-logs|docker-admin>
//   local        crea backend/.env y frontend/.env.local, el venv del backend e instala dependencias
//   docker-up    crea .env con una contraseña aleatoria si falta, construye y levanta todo (con bróker de desarrollo)
//   docker-down  detiene los contenedores (los datos se conservan; agregue --volumes para borrarlos)
//   docker-logs  sigue los registros
//   docker-admin crea el primer administrador dentro del contenedor de la API
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { randomBytes } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const win = process.platform === "win32";
const [cmd, ...extra] = process.argv.slice(2);

function run(exe, args, cwd = root) {
  const r = spawnSync(exe, args, { cwd, stdio: "inherit", shell: win && exe === "npm" });
  if (r.error?.code === "ENOENT") fail(`No se encontró "${exe}". Instálelo y vuelva a intentar.`);
  if (r.status !== 0) process.exit(r.status ?? 1);
}
function fail(msg) {
  console.error(`\n✗ ${msg}`);
  process.exit(1);
}
function copyIfMissing(from, to) {
  if (existsSync(path.join(root, to))) return console.log(`• ${to} ya existe, se conserva`);
  copyFileSync(path.join(root, from), path.join(root, to));
  console.log(`✓ ${to} creado`);
}
function setVar(file, key, value) {
  const p = path.join(root, file);
  const text = readFileSync(p, "utf8");
  const re = new RegExp(`^${key}=.*$`, "m");
  writeFileSync(p, re.test(text) ? text.replace(re, `${key}=${value}`) : `${text}\n${key}=${value}\n`);
}
function getVar(file, key) {
  const m = readFileSync(path.join(root, file), "utf8").match(new RegExp(`^${key}=(.*)$`, "m"));
  return m ? m[1].trim() : "";
}
function python() {
  for (const c of win ? ["py", "python"] : ["python3", "python"]) {
    const r = spawnSync(c, ["--version"], { stdio: "ignore" });
    if (r.status === 0) return c;
  }
  fail("No se encontró Python 3.12+.");
}

if (cmd === "local") {
  copyIfMissing("backend/.env.example", "backend/.env");
  setVar("backend/.env", "SESSION_COOKIE_SECURE", "false"); // HTTP local
  if (!existsSync(path.join(root, "frontend/.env.local"))) copyIfMissing("frontend/.env.example", "frontend/.env.local");
  const venvPy = path.join(root, "backend", ".venv", win ? "Scripts/python.exe" : "bin/python");
  if (!existsSync(venvPy)) run(python(), ["-m", "venv", ".venv"], path.join(root, "backend"));
  run(venvPy, ["-m", "pip", "install", "-r", "requirements.txt"], path.join(root, "backend"));
  run("npm", ["--prefix", "frontend", "install"]);
  console.log("\n✓ Listo. Inicie con:  npm run dev   (web en :3000, API en :8000/docs)");
} else if (cmd === "docker-up") {
  copyIfMissing(".env.example", ".env");
  if (!getVar(".env", "POSTGRES_PASSWORD")) {
    setVar(".env", "POSTGRES_PASSWORD", randomBytes(24).toString("hex"));
    console.log("✓ POSTGRES_PASSWORD generada en .env");
  }
  run("docker", ["compose", "--profile", "broker-dev", "up", "-d", "--build", ...extra]);
  console.log("\n✓ Web: http://localhost:3000   API: http://localhost:8000/docs");
  console.log("  Primer administrador:  npm run docker:admin");
} else if (cmd === "docker-down") {
  run("docker", ["compose", "--profile", "broker-dev", "down", ...extra]);
} else if (cmd === "docker-logs") {
  run("docker", ["compose", "logs", "-f", "--tail=100", ...extra]);
} else if (cmd === "docker-admin") {
  const name = extra[0], email = extra[1];
  if (!name || !email) fail('Uso: npm run docker:admin -- "Nombre Apellido" correo@ejemplo.org');
  run("docker", ["compose", "exec", "api", "python", "-m", "app.auth.create_admin", "--name", name, "--email", email]);
} else {
  fail("Uso: node scripts/setup.mjs <local|docker-up|docker-down|docker-logs|docker-admin>");
}
