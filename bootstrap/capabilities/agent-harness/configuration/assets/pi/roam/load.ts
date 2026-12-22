import { extractRefs, localCompanionBasename } from "./detect.js";

export const DEFAULT_MAX_DEPTH = 5;

type Source = { type: "reference" | "local"; ref: string; from: string };
type File = { path: string; content: string };
export interface LoadedContextFile {
  resolvedPath: string;
  source: Source;
  content: string;
}

export async function walkContext(
  roots: File[],
  maxDepth: number,
  read: (source: Source) => File | undefined | Promise<File | undefined>,
): Promise<LoadedContextFile[]> {
  const loaded: LoadedContextFile[] = [];
  async function walk({ path: from, content }: File, depth: number) {
    if (depth > maxDepth) return;
    const sources: Source[] = [];
    const companion = localCompanionBasename(from);
    if (companion) sources.push({ type: "local", from, ref: companion });
    for (const ref of extractRefs(content)) sources.push({ type: "reference", ref, from });
    for (const source of sources) {
      const file = await read(source);
      if (!file) continue;
      loaded.push({ resolvedPath: file.path, content: file.content, source });
      await walk(file, depth + 1);
    }
  }
  for (const root of roots) await walk(root, 1);
  return loaded;
}
