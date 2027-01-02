import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { Writable } from "node:stream";
import run, { getLogger, resolveConfig } from "@semantic-release/core";
import config from "../../release.config.mjs";

export function environment(home) {
  return {
    PATH: "/usr/bin:/bin", HOME: home, TMPDIR: home,
    GIT_CONFIG_GLOBAL: "/dev/null", GIT_CONFIG_NOSYSTEM: "1",
    GIT_TERMINAL_PROMPT: "0", GIT_ALLOW_PROTOCOL: "file",
    GIT_NO_REPLACE_OBJECTS: "1", GIT_OPTIONAL_LOCKS: "0",
    GIT_CEILING_DIRECTORIES: home, POETRY_VIRTUALENVS_CREATE: "false",
    POETRY_KEYRING_ENABLED: "false", PYTHONDONTWRITEBYTECODE: "1",
  };
}

export async function temporary(callback) {
  const home = mkdtempSync(join(tmpdir(), "review-"));
  try {
    return await callback(home, environment(home));
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
}

export function git(cwd, env, ...args) {
  return execFileSync("git", args, { cwd, env, encoding: "utf8", timeout: 30000,
    maxBuffer: 16 * 1024 * 1024, stdio: ["ignore", "pipe", "pipe"] });
}

// Core probes push permissions even in dry-run. Give it only local disposable refs.
export async function increment(repo, base, last) {
  return temporary(async (home, env) => {
    const bare = join(home, "origin.git");
    const remote = pathToFileURL(bare).href;
    const cwd = join(home, "work");
    git(home, env, "init", "--bare", "-b", "master", bare);
    git(bare, env, "fetch", "--no-tags", pathToFileURL(repo).href,
      "refs/heads/master:refs/heads/master", "refs/tags/*:refs/tags/*");
    git(home, env, "clone", "--no-checkout", remote, cwd);
    assert.equal(git(cwd, env, "rev-parse", "HEAD").trim(), base);
    writeFileSync(join(cwd, "package.json"), '{"private":true,"release":{}}');
    const before = git(bare, env, "show-ref");
    const sink = new Writable({ write(chunk, encoding, done) { done(); } });
    const trace = join(home, "trace");
    const context = {
      cwd, env: { ...env, GIT_TRACE2_EVENT: trace },
      envCi: { branch: "master", isPr: false },
      logger: getLogger({ stdout: sink, stderr: sink }), stdout: sink, stderr: sink,
    };
    const { options, plugins } = await resolveConfig(context,
      { ...config, repositoryUrl: remote }, { buildPlugins: true });
    assert.equal(options.repositoryUrl, remote);
    assert.equal(options.dryRun, true);
    assert.deepEqual(options.plugins, config.plugins);
    assert.deepEqual(Object.keys(options.plugins[0]).sort(),
      ["analyzeCommits", "generateNotes", "verifyConditions"]);
    const result = await run({ context: { ...context, options }, plugins });
    assert.equal(git(bare, env, "show-ref"), before);
    for (const line of readFileSync(trace, "utf8").trim().split("\n")) {
      const { event, argv } = JSON.parse(line);
      if (event === "start" && argv.includes("push")) {
        assert.ok(argv.includes("--dry-run") && argv.includes(remote));
      }
    }
    if (!result) return null;
    assert.equal(result.lastRelease.gitTag, last);
    assert.equal(result.nextRelease.gitHead, base);
    return result.nextRelease.version;
  });
}
