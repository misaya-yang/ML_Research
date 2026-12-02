#!/bin/sh
set -eu

# Run the upstream CLI at this revision with its locked production dependencies.
# Both source and dependencies go in a new directory, outside the upstream checkout.
upstream=${1:?expected the local pi repository}
runtime=${2:?expected a new runtime directory}
revision=cf8c2dc0fd0e23303cdd435ab603a97f6edf2daf
mkdir -p "$(dirname "$runtime")"
mkdir "$runtime"
runtime=$(cd "$runtime" && pwd -P)
git -C "$upstream" archive "$revision" --output="$runtime/source.tar" \
  pi-test.sh package.json package-lock.json tsconfig.json tsconfig.base.json ':(glob)**/package.json' \
  nix/model-catalog.json packages/ai/scripts/hydrate-model-catalog.ts packages/ai/scripts/model-data.ts \
  packages/coding-agent/src packages/coding-agent/docs packages/coding-agent/README.md \
  packages/coding-agent/CHANGELOG.md packages/agent/src packages/ai/src \
  packages/codemode/src packages/mcp/src packages/schema/src packages/telemetry/src packages/tui/src
tar -xf "$runtime/source.tar" -C "$runtime"
rm "$runtime/source.tar"
mkdir "$runtime/npm-home"
# Upstream keeps its public model catalog outside git and pins its digest in nix/.
catalog=$(node -p 'require(process.argv[1]).revision' "$runtime/nix/model-catalog.json")
env -i PATH="$PATH" curl -qfsS --proto '=https' \
  "https://pi.dev/api/models/revisions/$catalog?types=chat,image,classifier" -o "$runtime/models.all.json"
printf '%s  %s\n' "${catalog#sha256-}" "$runtime/models.all.json" | shasum -a 256 -c -
node "$runtime/packages/ai/scripts/hydrate-model-catalog.ts" "$runtime/models.all.json"
env -i PATH="$PATH" npm_config_cache="$runtime/npm-home/cache" npm_config_userconfig=/dev/null \
  npm_config_globalconfig="$runtime/npm-home/global.npmrc" npm_config_registry=https://registry.npmjs.org \
  npm ci --prefix "$runtime" --workspace=@earendil-works/pi-coding-agent --omit=dev \
  --ignore-scripts --no-audit --no-fund
printf '%s\n' "$revision" > "$runtime/revision"
env -i PATH="$PATH" PI_CODING_AGENT_DIR="$runtime/npm-home/pi" PI_OFFLINE=1 PI_TELEMETRY=0 \
  "$runtime/pi-test.sh" --version
