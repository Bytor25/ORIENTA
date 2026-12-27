// PreToolUse: limita la salida de pruebas y compilaciones a las últimas 100 líneas.
// "pipefail" conserva el código de salida real; sin él, "tail" ocultaría los fallos.
import { readFileSync } from "node:fs";

const PATRON =
  /^(uv run )?(pytest|python -m pytest)( [^;&|<>`$#\\\n]*)?$|^(npm|pnpm|yarn|bun)( run)? (test|build|lint|typecheck|format:check)( [^;&|<>`$#\\\n]*)?$|^(python -m )?ruff (check|format)( [^;&|<>`$#\\\n]*)?$|^python -m pip_audit( [^;&|<>`$#\\\n]*)?$/;

const { tool_input: entrada = {} } = JSON.parse(readFileSync(0, "utf8"));
const comando = entrada.command ?? "";

if (PATRON.test(comando)) {
  console.log(
    JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        updatedInput: { ...entrada, command: `set -o pipefail; ${comando} 2>&1 | tail -n 100` },
      },
    }),
  );
}
