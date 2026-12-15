// PostToolUse: formatea el archivo recién editado con la herramienta del proyecto.
// Solo formato, sin autocorrecciones: "ruff --fix" borraría imports que aún no se usan.
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { dirname, extname, join } from "node:path";

const archivo = JSON.parse(readFileSync(0, "utf8")).tool_input?.file_path;
if (!archivo || !existsSync(archivo)) process.exit(0);

function buscarHaciaArriba(candidatos) {
  for (let dir = dirname(archivo); ; dir = dirname(dir)) {
    for (const c of candidatos) {
      const ruta = join(dir, c);
      if (existsSync(ruta)) return ruta;
    }
    if (dir === dirname(dir)) return null;
  }
}

const ext = extname(archivo);
let r;
if (ext === ".py") {
  const ruff = buscarHaciaArriba([".venv/bin/ruff", ".venv/Scripts/ruff.exe"]) ?? "ruff";
  r = spawnSync(ruff, ["format", archivo], { encoding: "utf8" });
} else if ([".ts", ".tsx", ".js", ".jsx", ".mjs", ".css"].includes(ext)) {
  const prettier = buscarHaciaArriba(["node_modules/prettier/bin/prettier.cjs"]);
  if (prettier) {
    r = spawnSync(process.execPath, [prettier, "--write", "--log-level", "warn", archivo], {
      encoding: "utf8",
      cwd: dirname(archivo),
    });
  }
}

// Formateador no instalado: no se bloquea el trabajo.
if (!r || r.error?.code === "ENOENT" || r.status === 0) process.exit(0);
console.error(`No se pudo formatear ${archivo}:\n${(r.stderr ?? "").slice(0, 1500)}`);
process.exit(2);
