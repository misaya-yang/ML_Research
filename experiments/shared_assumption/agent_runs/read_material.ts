import { realpathSync, statSync } from "node:fs";
import { resolve, sep } from "node:path";
import { createReadToolDefinition } from "@earendil-works/pi-coding-agent";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export default function (pi: ExtensionAPI) {
  const root = realpathSync(process.cwd());
  const nativeRead = createReadToolDefinition(root);
  const turnLimit = Number(process.env.PI_PANEL_MAX_TURNS);
  let responses = 0;

  pi.registerTool({
    ...nativeRead,
    name: "read_material",
    description: "Read a public file from the supplied material directory. Line offset and limit are optional.",
    async execute(id, input, signal, onUpdate, ctx) {
      const path = resolve(root, input.path);
      if (!path.startsWith(root + sep)) throw new Error("Choose a listed material file.");
      const file = realpathSync(path);
      if (!file.startsWith(root + sep) || !statSync(file).isFile()) throw new Error("Choose a listed material file.");
      return nativeRead.execute(id, { ...input, path: file }, signal, onUpdate, ctx);
    },
  });

  pi.on("turn_end", (event, ctx) => {
    responses += 1;
    if (responses >= turnLimit && event.toolResults.length) ctx.abort();
  });
}
