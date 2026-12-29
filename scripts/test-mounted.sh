#!/usr/bin/env bash
# 真实挂载发行包，调用包内的 bwrap 参数生成器和 Node，不依赖宿主 Node。
set -euo pipefail
work=$(mktemp -d /tmp/dsh-mounted-XXXXXXXX)
"$1" --appimage-mount > "$work/mount" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true; rm -rf "$work"' EXIT
for _ in {1..100}; do
  grep -q '^/tmp/\.mount_' "$work/mount" && break
  sleep .1
done
app=$(head -1 "$work/mount")
[[ "$app" == /tmp/.mount_* ]]
findmnt -M "$app" -n -o FSTYPE | grep '^fuse'
node="$app/resources/runtime/primary-runtime/dependencies/node/bin/node"
mod="$app/resources/app/dsh/node_modules/@deepseek-ai/dsh-util-bwrap/lib/index.js"
mkdir "$work/workspace"
touch "$work/hidden"
APPDIR="$work" "$node" --input-type=module - "$mod" "$work" "$app" <<'JS'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const [mod, work, app] = process.argv.slice(2)
const { bwrapRunnerArgv } = await import(mod)
const workspaceRoot = work + '/workspace'
const check = `
  import assert from 'node:assert/strict'
  import { existsSync, writeFileSync } from 'node:fs'
  const [mode, mod, work, app] = process.argv.slice(1)
  await import(mod)
  const write = () => writeFileSync(work + '/workspace/result', 'OK')
  if (mode === 'workspace-write') {
    assert.equal(existsSync(work + '/hidden'), false)
    write()
  } else {
    assert.equal(existsSync(work + '/hidden'), true)
    assert.throws(write, {code: 'EROFS'})
  }
  assert.throws(() => writeFileSync(app + '/resources/write-test', ''), {code: 'EROFS'})
`
for (const mode of ['read-only', 'workspace-write']) {
  const [program, ...args] = bwrapRunnerArgv({ mode, workspaceRoot })
  console.log(mode, args)
  if (mode === 'workspace-write') {
    const mount = args.indexOf('--ro-bind', args.indexOf('--tmpfs') + 1)
    assert.deepEqual(args.slice(mount, mount + 3), ['--ro-bind', app + '/resources', app + '/resources'])
  }
  const result = spawnSync(program, [...args, '--', process.execPath, '--input-type=module',
    '-e', check, mode, mod, work, app], { cwd: workspaceRoot, stdio: 'inherit', timeout: 30000 })
  if (result.error) throw result.error
  assert.equal(result.status, 0)
  console.log(mode, 'PASS')
}
assert.equal(readFileSync(workspaceRoot + '/result', 'utf8'), 'OK')
JS
