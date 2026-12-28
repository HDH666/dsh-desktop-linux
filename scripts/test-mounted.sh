#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
"$1" --appimage-mount > "$work/mount" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -rf "$work"' EXIT
for _ in {1..100}; do
  grep -q '^/tmp/.mount_' "$work/mount" && break
  sleep .1
done
app=$(head -1 "$work/mount")
[[ "$app" == /tmp/.mount_* ]]
findmnt -T "$app"
node="$app/resources/runtime/primary-runtime/dependencies/node/bin/node"
"$node" -v
mod=$(find "$app/resources/app/dsh" -path '*/dsh-util-bwrap/lib/index.js' -print -quit)
echo "module=$mod"
test -n "$mod"
mkdir "$work/workspace"
touch "$work/hidden"
APPDIR="$app" "$node" --input-type=module - "$mod" "$work" <<'JS'
import {spawnSync} from 'node:child_process'
import assert from 'node:assert/strict'
const {bwrapRunnerArgv} = await import(process.argv[2])
const workspaceRoot = process.argv[3] + '/workspace'
for (const mode of ['read-only', 'workspace-write']) {
  const [program,...args] = bwrapRunnerArgv({mode, workspaceRoot})
  console.log(mode, args)
  const result = spawnSync(program, [...args,'--',process.execPath,'-e','console.log("Node OK")'],{encoding:'utf8'})
  console.log(result.stdout,result.stderr)
  assert.equal(result.status,0)
}
JS
