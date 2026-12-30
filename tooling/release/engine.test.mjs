import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { Writable } from "node:stream";
import run, { getLogger, resolveConfig } from "@semantic-release/core";
import config from "../../release.config.mjs";

assert.equal(process.env.GIT_ALLOW_PROTOCOL, "file", "Use npm run test:release");
assert.equal(process.env.GIT_CONFIG_NOSYSTEM, "1");
assert.equal(process.env.GIT_CONFIG_GLOBAL, "/dev/null");
assert.equal(process.env.HOME, process.env.TMPDIR);

async function isolated(callback) {
  const root = mkdtempSync(join(process.env.HOME, "scenario-"));
  try {
    return await callback(root);
  } finally {
    rmSync(root, { recursive: true, force: true });
    assert.ok(!existsSync(root));
  }
}

test("cleanup runs even when a scenario fails", async () => {
  let directory;
  await assert.rejects(isolated(root => {
    directory = root;
    throw new Error("intentional failure");
  }), /intentional failure/);
  assert.ok(!existsSync(directory));
});

function checkOptions(options, remote) {
  assert.equal(options.repositoryUrl, remote);
  assert.equal(options.dryRun, true);
  assert.deepEqual(options.branches, ["master"]);
  assert.equal(options.tagFormat, "v${version}");
  assert.deepEqual(options.plugins, config.plugins);
  assert.equal(options.plugins.length, 1);
  assert.deepEqual(Object.keys(options.plugins[0]).sort(),
    ["analyzeCommits", "generateNotes", "verifyConditions"]);
}

test("refuse an external URL before starting core", () => {
  assert.throws(() => checkOptions({ ...config, repositoryUrl: "https://example.invalid/repo" },
    "file:///local.git"), assert.AssertionError);
});

async function simulate(root, tag, messages, branch) {
  const cwd = join(root, "work");
  const bare = join(root, "origin.git");
  const remote = pathToFileURL(bare).href;
  const git = (dir, ...args) => execFileSync("git", args, { cwd: dir, encoding: "utf8" }).trim();
  const local = (...args) => git(cwd, ...args);

  git(root, "init", "-q", "-b", "master", cwd);
  local("config", "user.name", "Fixture");
  local("config", "user.email", "fixture@example.invalid");
  // Stop configuration discovery here, even when the runner has parent configs.
  writeFileSync(join(cwd, "package.json"), '{"private":true,"release":{}}\n');
  local("add", "package.json");
  local("commit", "-qm", "chore: baseline");
  if (tag) local("tag", tag);
  if (branch !== "master") local("switch", "-qc", branch);
  for (const message of messages) {
    if (message === null) local("revert", "--no-edit", "HEAD");
    else {
      writeFileSync(join(cwd, "example.txt"), message);
      local("add", "example.txt");
      local("commit", "-qm", message);
    }
  }
  git(root, "clone", "--bare", "--no-local", "-q", cwd, bare);
  local("remote", "add", "origin", remote);
  assert.equal(local("remote", "get-url", "origin"), remote);

  const snapshot = () => ({
    head: local("rev-parse", "HEAD"),
    branch: local("symbolic-ref", "HEAD"),
    tree: local("status", "--porcelain", "--ignored", "-uall"),
    tags: local("tag", "--list"),
    refs: local("show-ref"),
    remoteHead: git(bare, "rev-parse", "HEAD"),
    remoteRefs: git(bare, "show-ref"),
    files: local("ls-files").split("\n").map(file => [file, readFileSync(join(cwd, file))]),
    config: local("config", "--local", "--list"),
  });
  const before = snapshot();
  assert.equal(before.tree, "");
  const trace = join(root, "trace.json");
  const output = new Writable({ write(chunk, encoding, done) { done(); } });
  const context = {
    cwd, env: { ...process.env, GIT_TRACE2_EVENT: trace },
    envCi: { branch: local("branch", "--show-current"), isPr: false },
    stdout: output, stderr: output, logger: getLogger({ stdout: output, stderr: output }),
  };
  try {
    assert.deepEqual(Object.keys(config).sort(), ["branches", "dryRun", "plugins", "tagFormat"]);
    checkOptions({ ...config, repositoryUrl: remote }, remote);
    const { options, plugins } = await resolveConfig(context, {
      ...config, repositoryUrl: remote,
    }, { buildPlugins: true });
    checkOptions(options, remote);
    return await run({ context: { ...context, options }, plugins });
  } finally {
    assert.deepEqual(snapshot(), before);
    const events = readFileSync(trace, "utf8").trim().split("\n").map(line => JSON.parse(line));
    const pushes = events.filter(e => e.event === "start" && e.argv.includes("push"));
    assert.ok(pushes.length > 0, "missing Git permission probe");
    for (const { argv } of pushes) {
      assert.ok(argv.includes("--dry-run") && argv.includes(remote));
    }
  }
}

for (const [tag, messages, expected, branch = "master"] of [
  [null, ["feat: first feature"], "blocked"],
  ["v0.1.0", ["fix: restore input"], "0.1.1"],
  ["v0.1.0", ["feat: add votes"], "0.2.0"],
  ["v0.1.0", ["build!: drop support"], "0.2.0"],
  ["v1.0.0", ["fix: restore input"], "1.0.1"],
  ["v1.0.0", ["feat: add votes"], "1.1.0"],
  ["v1.0.0", ["docs(api)!: remove field"], "2.0.0"],
  ["v0.1.0", ["docs: usage"], false],
  ["v1.0.0", ["feat: add votes", "fix: typo", "chore: change\n\nBREAKING CHANGE: migration"], "2.0.0"],
  ["v0.1.0", ["feat: change", null], false],
  ["v0.1.0", ["revert: standalone"], false],
  ["v0.1.0", ["feat: experiment"], false, "development"],
  ["vbad", ["fix: change"], "blocked"],
]) {
  test(`${branch} from ${tag}: ${messages.join(" + ")} => ${expected}`, async () => {
    const result = isolated(root => simulate(root, tag, messages, branch));
    if (expected === "blocked") {
      await assert.rejects(result, /Bootstrap requires review/);
    } else if (!expected) {
      assert.equal(await result, false);
    } else {
      const { lastRelease, nextRelease, releases } = await result;
      assert.equal(lastRelease.gitTag, tag);
      assert.equal(nextRelease.version, expected);
      assert.equal(nextRelease.gitTag, "v" + expected);
      assert.ok(nextRelease.notes.includes(expected));
      // Core 1.0.0 copies nextRelease into the result of its no-op publish step.
      assert.deepEqual(releases, [nextRelease]);
    }
  });
}
