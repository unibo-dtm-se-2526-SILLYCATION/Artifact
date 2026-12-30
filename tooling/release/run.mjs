import { spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Start Node itself outside the checkout. Even subprocesses that inherit the
// default environment get neither the developer's credentials nor CI tokens.
const home = mkdtempSync(join(tmpdir(), "sillycation-release-"));
try {
  const tests = readdirSync(import.meta.dirname)
    .filter(name => name.endsWith(".test.mjs"))
    .map(name => join(import.meta.dirname, name));
  if (!tests.length) throw new Error("Missing release tests");
  const result = spawnSync(process.execPath, ["--test", ...tests], {
    cwd: home,
    stdio: "inherit",
    env: {
      PATH: "/usr/bin:/bin",
      HOME: home,
      TMPDIR: home,
      GIT_CONFIG_GLOBAL: "/dev/null",
      GIT_CONFIG_NOSYSTEM: "1",
      GIT_TERMINAL_PROMPT: "0",
      GIT_ALLOW_PROTOCOL: "file",
      GIT_CEILING_DIRECTORIES: home,
    },
  });
  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
} finally {
  rmSync(home, { recursive: true, force: true });
}
