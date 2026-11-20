import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const mode = process.argv[2];

if (!["dev", "start"].includes(mode)) {
  console.error("Uso: node scripts/run-services.mjs <dev|start>");
  process.exit(1);
}

const rootDirectory = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
);
const frontendDirectory = path.join(rootDirectory, "frontend");
const backendDirectory = path.join(rootDirectory, "backend");
const nextCli = path.join(
  frontendDirectory,
  "node_modules",
  "next",
  "dist",
  "bin",
  "next",
);
const pythonExecutable =
  process.platform === "win32"
    ? path.join(backendDirectory, ".venv", "Scripts", "python.exe")
    : path.join(backendDirectory, ".venv", "bin", "python");

const requiredFiles = [
  [nextCli, "No se encontró Next.js. Ejecuta: npm run setup"],
  [
    pythonExecutable,
    "No se encontró el entorno virtual del backend (backend/.venv). Ejecuta: npm run setup",
  ],
];

for (const [file, message] of requiredFiles) {
  if (!existsSync(file)) {
    console.error(message);
    process.exit(1);
  }
}

const children = [];
let shuttingDown = false;

function run(name, executable, args, cwd) {
  const child = spawn(executable, args, {
    cwd,
    env: process.env,
    stdio: "inherit",
  });

  children.push(child);

  child.on("error", (error) => {
    console.error(`[${name}] No se pudo iniciar: ${error.message}`);
    shutdown(1);
  });

  child.on("exit", (code, signal) => {
    if (shuttingDown) return;

    const reason = signal ? `señal ${signal}` : `código ${code ?? 1}`;
    console.error(`[${name}] terminó con ${reason}. Cerrando los servicios...`);
    shutdown(code ?? 1);
  });
}

function shutdown(exitCode = 0) {
  if (shuttingDown) return;
  shuttingDown = true;

  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) {
      child.kill("SIGTERM");
    }
  }

  setTimeout(() => process.exit(exitCode), 500);
}

process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

const nextCommand = mode === "dev" ? "dev" : "start";
const uvicornArguments = ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0"];

if (mode === "dev") {
  uvicornArguments.push("--reload");
}

console.log(
  `Iniciando frontend (${nextCommand}) y backend${mode === "dev" ? " con recarga automática" : ""}...`,
);
run("frontend", process.execPath, [nextCli, nextCommand], frontendDirectory);
run("backend", pythonExecutable, uvicornArguments, backendDirectory);
