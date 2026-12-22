import { readdirSync, readFileSync, realpathSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { walkContext } from "./load.js";

export interface ReferenceNotifier {
  notify(message: string, type?: "info" | "warning" | "error"): void;
}

function canonicalize(filePath: string): string {
  try {
    return realpathSync(filePath);
  } catch {
    return path.resolve(filePath);
  }
}

function expandHome(value: string): string {
  if (value === "~") return os.homedir();
  if (value.startsWith("~/")) return path.join(os.homedir(), value.slice(2));
  return value;
}

function resolveRef(ref: string, baseDir: string): string {
  const expanded = expandHome(ref);
  return path.isAbsolute(expanded) ? expanded : path.resolve(baseDir, expanded);
}

function isMissingFile(error: unknown): boolean {
  return (
    error instanceof Error && "code" in error && (error as NodeJS.ErrnoException).code === "ENOENT"
  );
}

function findLocalCompanion(contextPath: string, expectedBasename: string): string | undefined {
  const directory = path.dirname(contextPath);
  const matchingBasenames = readdirSync(directory)
    .filter((basename) => basename.toUpperCase() === expectedBasename.toUpperCase())
    .sort((left, right) => {
      if (left === expectedBasename) return -1;
      if (right === expectedBasename) return 1;
      return left.localeCompare(right);
    });
  const basename = matchingBasenames[0];
  return basename ? path.join(directory, basename) : undefined;
}

/**
 * Walk the `@`-references found in each root context file and its optional
 * matching local companion. Recurses up to maxDepth, guarding against
 * cycles and files already present in the prompt via `preloaded`.
 */
export function collectContextFiles(
  roots: Array<{ path: string; content: string }>,
  preloaded: Array<{ path: string }>,
  maxDepth: number,
  ui: ReferenceNotifier,
  scope?: string,
) {
  const seen = new Set(preloaded.map((file) => canonicalize(file.path)));
  return walkContext(roots, maxDepth, (source) => {
    let resolvedPath =
      source.type === "local"
        ? findLocalCompanion(source.from, source.ref)
        : resolveRef(source.ref, path.dirname(source.from));
    if (!resolvedPath) return;

    let content: string;
    try {
      const canonical = scope ? realpathSync(resolvedPath) : canonicalize(resolvedPath);
      if (seen.has(canonical)) return;
      seen.add(canonical);
      if (scope) {
        if (!canonical.startsWith(scope + path.sep)) {
          ui.notify(`Skipping instruction outside ${scope}: ${resolvedPath}`, "warning");
          return;
        }
        resolvedPath = canonical;
      }
      content = readFileSync(resolvedPath, "utf-8");
    } catch (error) {
      if (source.type === "local" && isMissingFile(error)) return;
      const message = error instanceof Error ? error.message : String(error);
      const origin =
        source.type === "reference"
          ? `@${source.ref} referenced from ${source.from}`
          : `${resolvedPath} alongside ${source.from}`;
      ui.notify(`Could not load ${origin}: ${message}`, "error");
      return;
    }

    return { path: resolvedPath, content };
  });
}
