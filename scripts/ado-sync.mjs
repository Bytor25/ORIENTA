#!/usr/bin/env node
// Sincroniza commits de GitHub con Azure Boards a partir de trailers "ADO:".
// Sin dependencias: requiere Node 20 o superior.
//
//   node scripts/ado-sync.mjs validar <archivo-mensaje>   (hook commit-msg)
//   node scripts/ado-sync.mjs sincronizar [--simular]     (GitHub Actions)
//
// Formato, una línea por elemento, al final del mensaje:
//   ADO: AB#123 avance | Ya se validan los rangos de PM2.5
//   ADO: AB#124 cerrar
//   ADO: sin-item

import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const ACCIONES = ["iniciar", "avance", "resolver", "cerrar", "reabrir"];
const FINALES = new Set(["resolver", "cerrar"]);
const TERMINADAS = new Set(["Completed", "Removed"]);
const MAX_NIVELES = 5;

const RE_ASUNTO =
  /^(feat|fix|refactor|perf|test|docs|build|ci|chore|style|revert)(\([a-z0-9-]+\))?!?: \S.*$/;
const RE_TRAILER = new RegExp(
  `^ADO:\\s*(?:(sin-item)|AB#(\\d+)\\s+(${ACCIONES.join("|")})(?:\\s*\\|\\s*(.+))?)\\s*$`,
  "i",
);
// Palabras que la integración nativa de Azure Boards interpreta como cambio de estado.
const RE_NATIVA = /\b(fix|fixes|fixed|close|closes|closed|resolve|resolves|resolved|done)\s+AB#\d+/i;

export function interpretar(mensaje) {
  const lineas = mensaje
    .split(/\r?\n/)
    .filter((l) => !l.startsWith("#"))
    .map((l) => l.trimEnd());
  const asunto = lineas.find((l) => l.trim()) ?? "";
  const errores = [];
  const items = [];
  let sinItem = false;

  for (const linea of lineas) {
    if (!/^ADO:/i.test(linea)) continue;
    const m = RE_TRAILER.exec(linea);
    if (!m) {
      errores.push(`Trailer inválido: "${linea}". Acciones: ${ACCIONES.join(", ")}.`);
    } else if (m[1]) {
      sinItem = true;
    } else {
      const id = Number(m[2]);
      if (items.some((i) => i.id === id)) errores.push(`AB#${id} aparece más de una vez.`);
      else items.push({ id, accion: m[3].toLowerCase(), nota: m[4]?.trim() ?? "" });
    }
  }

  if (!RE_ASUNTO.test(asunto)) {
    errores.push(`El asunto no sigue Conventional Commits: "${asunto}".`);
  }
  if (asunto.length > 100) errores.push("El asunto supera 100 caracteres.");
  if (!items.length && !sinItem) {
    errores.push('Falta "ADO: AB#<id> <acción>" o "ADO: sin-item".');
  }
  if (items.length && sinItem) errores.push('"sin-item" no se combina con elementos AB#.');
  if (RE_NATIVA.test(mensaje)) {
    errores.push('No uses "Fixes AB#..." ni similares: duplicaría el cambio de estado.');
  }
  return { asunto, items, errores };
}

const escapar = (t) =>
  t.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

class AzureBoards {
  constructor({ base, proyecto, pat, simular }) {
    this.base = base.replace(/\/$/, "");
    this.proyecto = encodeURIComponent(proyecto);
    this.nombreProyecto = proyecto;
    this.auth = `Basic ${Buffer.from(`:${pat}`).toString("base64")}`;
    this.simular = simular;
    this.estados = new Map();
  }

  async pedir(metodo, ruta, cuerpo, tipo = "application/json") {
    const r = await fetch(`${this.base}${ruta}`, {
      method: metodo,
      headers: { Authorization: this.auth, "Content-Type": tipo, Accept: "application/json" },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      signal: AbortSignal.timeout(20_000),
    });
    const texto = await r.text();
    // Con un PAT inválido Azure DevOps puede responder 203 con HTML de inicio de sesión.
    if (r.status === 203 || !(r.headers.get("content-type") ?? "").includes("json")) {
      throw new Error(`Azure DevOps no devolvió JSON (HTTP ${r.status}). Revisa el PAT y la organización.`);
    }
    const datos = JSON.parse(texto);
    if (!r.ok) {
      const e = new Error(`${metodo} HTTP ${r.status}: ${datos.message ?? "sin detalle"}`);
      e.status = r.status;
      throw e;
    }
    return datos;
  }

  async elemento(id) {
    const d = await this.pedir("GET", `/_apis/wit/workitems/${id}?$expand=relations&api-version=7.1`);
    const enlaces = (rel) =>
      (d.relations ?? [])
        .filter((x) => x.rel === rel)
        .map((x) => Number(x.url.split("/").pop()));
    return {
      id,
      rev: d.rev,
      tipo: d.fields["System.WorkItemType"],
      estado: d.fields["System.State"],
      proyecto: d.fields["System.TeamProject"],
      padre: enlaces("System.LinkTypes.Hierarchy-Reverse")[0],
      hijos: enlaces("System.LinkTypes.Hierarchy-Forward"),
    };
  }

  async estadosDe(tipo) {
    if (!this.estados.has(tipo)) {
      const d = await this.pedir(
        "GET",
        `/${this.proyecto}/_apis/wit/workitemtypes/${encodeURIComponent(tipo)}/states?api-version=7.1`,
      );
      this.estados.set(tipo, d.value);
    }
    return this.estados.get(tipo);
  }

  async categoria(el) {
    return (await this.estadosDe(el.tipo)).find((e) => e.name === el.estado)?.category;
  }

  async hijosAbiertos(el) {
    const abiertos = [];
    for (const id of el.hijos) {
      const hijo = await this.elemento(id);
      if (!TERMINADAS.has(await this.categoria(hijo))) abiertos.push(id);
    }
    return abiertos;
  }

  // Mueve el elemento al primer estado de la categoría. Devuelve el nombre del nuevo estado.
  async mover(el, categoria) {
    const destino = (await this.estadosDe(el.tipo)).find((e) => e.category === categoria);
    if (!destino) return null;
    if (!this.simular) {
      await this.pedir(
        "PATCH",
        `/_apis/wit/workitems/${el.id}?api-version=7.1`,
        [
          { op: "test", path: "/rev", value: el.rev },
          { op: "add", path: "/fields/System.State", value: destino.name },
        ],
        "application/json-patch+json",
      );
    }
    console.log(`AB#${el.id} (${el.tipo}): ${el.estado} -> ${destino.name}`);
    return destino.name;
  }

  rutaComentarios(id, extra = "") {
    return `/${this.proyecto}/_apis/wit/workItems/${id}/comments?${extra}api-version=7.1-preview.4`;
  }

  async yaComentado(id, marca) {
    let token = "";
    do {
      const extra = `$top=200&${token ? `continuationToken=${encodeURIComponent(token)}&` : ""}`;
      const d = await this.pedir("GET", this.rutaComentarios(id, extra));
      if ((d.comments ?? []).some((c) => c.text?.includes(marca))) return true;
      token = d.continuationToken ?? "";
    } while (token);
    return false;
  }

  async comentar(id, html) {
    if (!this.simular) await this.pedir("POST", this.rutaComentarios(id), { text: html });
    console.log(`AB#${id}: comentario agregado`);
  }
}

// Reglas de transición según categoría: sirven para Agile, Scrum, Basic y procesos heredados.
async function transicion(api, el, accion, enPrincipal) {
  const actual = await api.categoria(el);
  if (accion === "reabrir") {
    return actual === "Completed" || actual === "Resolved"
      ? { estado: await api.mover(el, "InProgress"), categoria: "InProgress" }
      : {};
  }
  if (FINALES.has(accion) && enPrincipal) {
    if (TERMINADAS.has(actual)) return {};
    if (accion === "resolver") {
      if (actual === "Resolved") return {};
      const estado = await api.mover(el, "Resolved");
      return estado
        ? { estado, categoria: "Resolved" }
        : { aviso: "El proceso no tiene estado de categoría Resolved; no se cambió el estado." };
    }
    const abiertos = await api.hijosAbiertos(el);
    if (abiertos.length) {
      return { aviso: `No se cerró: hijos abiertos ${abiertos.map((i) => `AB#${i}`).join(", ")}.` };
    }
    return { estado: await api.mover(el, "Completed"), categoria: "Completed" };
  }
  return actual === "Proposed"
    ? { estado: await api.mover(el, "InProgress"), categoria: "InProgress" }
    : {};
}

async function propagar(api, el, categoria, marca, cerrarPadres, nivel = 0) {
  if (!el.padre || nivel >= MAX_NIVELES) return;
  const padre = await api.elemento(el.padre);
  const actual = await api.categoria(padre);

  if (categoria === "InProgress" && actual === "Proposed") {
    await api.mover(padre, "InProgress");
    await propagar(api, padre, "InProgress", marca, cerrarPadres, nivel + 1);
  }
  if (categoria === "Completed" && !TERMINADAS.has(actual)) {
    const abiertos = (await api.hijosAbiertos(padre)).filter((id) => id !== el.id);
    if (abiertos.length) return;
    // Marca propia: con la del commit, un "cerrar" explícito del padre se daría por hecho.
    const marcaHijos = `${marca.split("/")[0]}/hijos`;
    if (cerrarPadres) {
      await api.mover(padre, "Completed");
      await propagar(api, padre, "Completed", marca, cerrarPadres, nivel + 1);
    } else if (!(await api.yaComentado(padre.id, marcaHijos))) {
      await api.comentar(
        padre.id,
        `<p>Todos los elementos hijos están terminados. Candidato a cierre.</p><p><small>${marcaHijos}</small></p>`,
      );
    }
  }
}

export async function procesarCommit(api, commit, opciones) {
  const { items } = interpretar(commit.mensaje);
  const fallos = [];
  for (const { id, accion, nota } of items) {
    try {
      const final = FINALES.has(accion);
      const marca = `${commit.sha}/${final && opciones.enPrincipal ? "final" : "avance"}`;
      if (await api.yaComentado(id, marca)) {
        console.log(`AB#${id}: ${commit.sha.slice(0, 7)} ya sincronizado`);
        continue;
      }
      // Un avance ya registrado en la rama no se repite al integrarla: conserva el SHA.
      const el = await api.elemento(id);
      if (el.proyecto !== api.nombreProyecto) {
        throw new Error(`pertenece al proyecto "${el.proyecto}", no a "${api.nombreProyecto}"`);
      }
      const r = await transicion(api, el, accion, opciones.enPrincipal);
      if (r.categoria) await propagar(api, el, r.categoria, marca, opciones.cerrarPadres);

      const partes = [
        `<p><b>${escapar(commit.asunto)}</b></p>`,
        nota && `<p>${escapar(nota)}</p>`,
        `<p>Commit <a href="${opciones.urlRepo}/commit/${commit.sha}">${commit.sha.slice(0, 7)}</a>` +
          ` en <code>${escapar(opciones.rama)}</code> por ${escapar(commit.autor)}. ${escapar(commit.resumen)}</p>`,
        r.estado && `<p>Estado: ${escapar(el.estado)} → ${escapar(r.estado)}</p>`,
        r.aviso && `<p>${escapar(r.aviso)}</p>`,
        final && !opciones.enPrincipal &&
          `<p>La acción "${accion}" se aplicará al integrar en ${escapar(opciones.principal)}.</p>`,
        `<p><small>${marca}</small></p>`,
      ];
      // El comentario va al final: si algo falla antes, reintentar el workflow lo completa.
      await api.comentar(id, partes.filter(Boolean).join(""));
      if (r.aviso) console.log(`::warning::AB#${id}: ${r.aviso}`);
    } catch (e) {
      fallos.push(`AB#${id} (${commit.sha.slice(0, 7)}): ${e.message}`);
    }
  }
  return fallos;
}

const git = (...args) => execFileSync("git", args, { encoding: "utf8", maxBuffer: 32e6 }).trim();

function existeCommit(sha) {
  try {
    git("cat-file", "-e", `${sha}^{commit}`);
    return true;
  } catch {
    return false;
  }
}

function leerCommits(antes, despues, principal, enPrincipal) {
  let rango;
  if (antes && !/^0+$/.test(antes) && existeCommit(antes)) rango = [`${antes}..${despues}`];
  else if (enPrincipal) rango = ["-1", despues];
  else rango = [`origin/${principal}..${despues}`];
  const shas = git("rev-list", "--reverse", ...rango).split("\n").filter(Boolean);
  return shas.map((sha) => ({
    sha,
    mensaje: git("show", "-s", "--format=%B", sha),
    asunto: git("show", "-s", "--format=%s", sha),
    autor: git("show", "-s", "--format=%an", sha),
    resumen: git("show", "--shortstat", "--format=", sha),
  }));
}

function variable(nombre) {
  const v = process.env[nombre];
  if (!v) throw new Error(`Falta la variable ${nombre}.`);
  return v;
}

async function sincronizar(simular) {
  const principal = variable("RAMA_PRINCIPAL");
  const rama = variable("GITHUB_REF_NAME");
  const opciones = {
    rama,
    principal,
    enPrincipal: rama === principal,
    cerrarPadres: process.env.ADO_CERRAR_PADRES === "true",
    urlRepo: `${variable("GITHUB_SERVER_URL")}/${variable("GITHUB_REPOSITORY")}`,
  };
  const api = new AzureBoards({
    base: process.env.ADO_BASE_URL || `https://dev.azure.com/${encodeURIComponent(variable("ADO_ORG"))}`,
    proyecto: variable("ADO_PROJECT"),
    pat: variable("ADO_PAT"),
    simular,
  });
  const commits = leerCommits(process.env.SHA_ANTES, variable("GITHUB_SHA"), principal, opciones.enPrincipal);
  const fallos = [];
  for (const c of commits) fallos.push(...(await procesarCommit(api, c, opciones)));
  for (const f of fallos) console.log(`::error::${f}`);
  console.log(`${commits.length} commits revisados, ${fallos.length} fallos.`);
  return fallos.length ? 1 : 0;
}

function validar(archivo) {
  const mensaje = readFileSync(archivo, "utf8");
  if (/^(Merge |Revert "|fixup!|squash!)/.test(mensaje)) return 0;
  const { errores } = interpretar(mensaje);
  for (const e of errores) console.error(`commit-msg: ${e}`);
  return errores.length ? 1 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [orden, arg] = process.argv.slice(2);
  try {
    if (orden === "validar" && arg) process.exitCode = validar(arg);
    else if (orden === "sincronizar") process.exitCode = await sincronizar(arg === "--simular");
    else {
      console.error("Uso: ado-sync.mjs validar <archivo> | sincronizar [--simular]");
      process.exitCode = 2;
    }
  } catch (e) {
    console.error(`::error::${e.message}`);
    process.exitCode = 1;
  }
}
