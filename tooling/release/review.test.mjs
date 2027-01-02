import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";
import { review } from "./review.mjs";
import { git, temporary } from "./sandbox.mjs";

assert.equal(process.env.GIT_ALLOW_PROTOCOL, "file", "Use npm run test:review");
assert.equal(process.env.HOME, process.env.TMPDIR);
assert.equal(process.env.GIT_CONFIG_NOSYSTEM, "1");
for (const name of ["SSH_AUTH_SOCK", "GITHUB_TOKEN", "GH_TOKEN", "NPM_TOKEN", "PYPI_TOKEN"]) {
  assert.equal(process.env[name], undefined);
}

const root = resolve(import.meta.dirname, "../..");
const original = `# Sillycation changelog

## Unreleased

Sillycation has no official releases yet. The version declared in
[pyproject.toml](pyproject.toml) is \`0.1.0\`.

Future release notes will be generated from changes made to Sillycation.
The [original Python template changelog](docs/history/template-changelog.md)
records the template's 18 releases, from \`1.0.0\` to \`2.4.1\`. All of those
versions belong to the template.
`;
const header = "# Sillycation changelog\n\n## Unreleased\n\n";
const bootstrap = { bootstrap: true };

function scenario(name, callback, version = "0.1.0") {
  test(name, async () => {
    let path;
    try {
      await temporary(async (home, env) => {
        path = home;
        const repo = join(home, "repo");
        const bare = join(home, "remote.git");
        git(home, env, "init", "-q", "-b", "master", repo);
        const g = (...args) => git(repo, env, ...args).trim();
        const read = file => readFileSync(join(repo, file), "utf8");
        const write = (file, text) => writeFileSync(join(repo, file), text);
        const commit = message => {
          g("add", ".");
          g("commit", "--allow-empty", "-qm", message);
          return g("rev-parse", "HEAD");
        };
        g("config", "user.name", "Fixture");
        g("config", "user.email", "fixture@example.invalid");
        commit("feat: inherited template");
        const start = commit("chore: initialize template");
        write("pyproject.toml", readFileSync(join(root, "pyproject.toml"), "utf8")
          .replace(/^authors = .*$/m, 'authors = ["Fixture"]'));
        write("CHANGELOG.md", version ? header+"## v0.1.0\n\nFirst notes\n" : original);
        write("poetry.lock", readFileSync(join(root, "poetry.lock"), "utf8"));
        commit("feat: trip dashboard (#9)");
        const tags = [];
        if (version) {
          g("tag", "v0.1.0");
          tags.push("v0.1.0");
          if (version !== "0.1.0") {
            write("pyproject.toml", read("pyproject.toml").replace('version = "0.1.0"', `version = "${version}"`));
            write("CHANGELOG.md", header+`## v${version}\n\nStable\n\n`+read("CHANGELOG.md").slice(header.length));
            commit("chore(release): stabilize");
            g("tag", "v"+version);
            tags.push("v"+version);
          }
        }
        git(home, env, "clone", "-q", "--bare", "--no-local", repo, bare);
        g("remote", "add", "origin", pathToFileURL(bare).href);
        const remote = () => git(bare, env, "show-ref");
        const state = { branches: [], pulls: [], releases: tags,
          tags: tags.map(t => [t, g("rev-parse", t)]), master: g("rev-parse", "master") };
        function publishFixtureBase(message) {
          state.master = commit(message);
          g("push", "-q", "origin", "master");
          return state.master;
        }
        async function run(mode = "preview", opts = {}, snapshot = () => state, lower = start) {
          const before = [remote(), g("show-ref")];
          try {
            return await review(repo, mode, opts, snapshot, lower);
          } finally {
            assert.deepEqual([remote(), g("show-ref")], before);
          }
        }
        function branch(next, opts = {}) {
          g("switch", "-qc", "release/v"+next);
          return { ...opts, candidate: next, base: state.master };
        }
        await callback({ repo, home, env, g, read, write, state, run, start, branch, commit,
          advance: publishFixtureBase });
      });
    } finally {
      assert.ok(path && !existsSync(path));
    }
  });
}

scenario("bootstrap: exclusive boundary, deterministic PR, duplicate prevention", async f => {
  const plan = await f.run("preview", bootstrap);
  assert.equal(plan.next, "0.1.0");
  assert.match(plan.body, /trip dashboard.*#9/);
  assert.ok(plan.body.includes(f.start+"..."+f.state.master));
  assert.doesNotMatch(plan.body, /inherited template|initialize template/);
  assert.equal(f.g("status", "--porcelain"), "");
  const opts = f.branch(plan.next, bootstrap);
  assert.deepEqual(await f.run("prepare", opts), plan);
  const once = f.read("CHANGELOG.md");
  assert.equal(f.g("diff", "--name-only"), "CHANGELOG.md");
  await f.run("prepare", opts);
  assert.equal(f.read("CHANGELOG.md"), once);
  assert.deepEqual(await f.run("verify", opts), plan);
  const sha = f.commit(plan.title);
  f.state.branches.push([plan.branch, sha]);
  f.state.pulls.push([plan.branch, sha]);
  assert.deepEqual(await f.run("verify", opts), plan);
}, null);

for (const [message, next, prior] of [
  ["fix: restore trips (#7)", "0.1.1"],
  ["perf: faster", "0.1.1"],
  ["feat: dashboard", "0.2.0"],
  ["fix!: remove obsolete API", "0.2.0"],
  ["feat!: change contract", "2.0.0", "1.0.0"],
]) {
  scenario("ordinary "+message, async f => {
    const sha = f.advance(message);
    const plan = await f.run();
    assert.equal(plan.next, next);
    assert.ok(plan.body.includes("/commit/"+sha));
    if (message.includes("!")) assert.match(plan.body, /BREAKING CHANGES/);
    const opts = f.branch(next);
    const lock = f.read("poetry.lock");
    await f.run("prepare", opts);
    assert.equal(f.read("poetry.lock"), lock);
    assert.ok(f.read("pyproject.toml").includes(`version = "${next}"`));
    assert.ok(f.read("CHANGELOG.md").includes("First notes"));
    assert.deepEqual(await f.run("verify", opts), plan);
  }, prior);
}

scenario("docs only: no write", async f => {
  f.advance("docs: note");
  assert.equal(await f.run(), null);
  await assert.rejects(f.run("prepare", f.branch("0.1.1")), /No release/);
  assert.equal(f.g("status","--porcelain"), "");
});

scenario("matching revert cancels increment", async f => {
  const sha = f.advance("feat: change");
  f.advance(`Revert "feat: change"\n\nThis reverts commit ${sha}.`);
  assert.equal(await f.run(), null);
});

scenario("candidate distributions match the prepared metadata", async f => {
  const sources = git(root, f.env, "ls-files", "-z", "--", "sillycation").split("\0").filter(Boolean);
  for (const file of [...sources, "LICENSE", "scripts/check_distribution.py",
    "scripts/distribution_smoke.py", "scripts/docker_smoke_test.py"]) {
    mkdirSync(dirname(join(f.repo, file)), { recursive: true });
    cpSync(join(root, file), join(f.repo, file));
  }
  f.write("README.md", "# Fixture\n");
  f.advance("fix: restore dashboard");
  const opts = f.branch("0.1.1");
  await f.run("prepare", opts);
  await f.run("verify", opts);
  assert.ok(f.read("CHANGELOG.md").startsWith(header+"## v0.1.1\n"));
  const out = join(f.home, "packages");
  const check = `
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
import check_distribution as c
out = Path(sys.argv[1])
c.command(c.ROOT, sys.executable, "-m", "poetry", "build", "-o", out)
source = c.manifest()
wheel = c.inspect(out / c.WHEEL, source)
archive = c.inspect(out / c.SOURCE, source)
c.require(archive["PKG-INFO"] == wheel[c.INFO + "METADATA"], "Metadata differs")
`;
  const args = process.env.REVIEW_INSTALL === "1" ? ["scripts/check_distribution.py"] : ["-c", check];
  execFileSync(process.env.RELEASE_PYTHON, ["-B", ...args, out],
    { cwd: f.repo, env: f.env, stdio: "inherit", timeout: 600000 });
  for (const suffix of ["-py3-none-any.whl", ".tar.gz"]) {
    assert.ok(readdirSync(out).includes("sillycation-0.1.1"+suffix));
  }
  await f.run("verify", opts);
});

scenario("promotion requires exact intent and still needs review", async f => {
  f.advance("feat!: change");
  await assert.rejects(f.run("preview", { promote: "1.1.0" }), /Invalid promotion/);
  const intent = { promote: "1.0.0" };
  const opts = f.branch("1.0.0", intent);
  const plan = await f.run("prepare", opts);
  assert.match(plan.body, /explicit promotion/);
  assert.doesNotMatch(plan.body, /MVP/);
  assert.deepEqual(await f.run("verify", opts), plan);
});

scenario("no repeated promotion", async f => {
  await assert.rejects(f.run("preview", { promote: "1.0.0" }), /Invalid promotion/);
}, "1.0.0");

scenario("missing or misplaced boundary", async f => {
  for (const lower of ["a".repeat(40), f.state.master]) {
    await assert.rejects(f.run("preview", bootstrap, undefined, lower), /template boundary/);
  }
}, null);

scenario("no implicit bootstrap or promotion", async f => {
  for (const opts of [{}, { ...bootstrap, promote: "1.0.0" }]) {
    await assert.rejects(f.run("preview", opts), /Bootstrap/);
  }
}, null);

scenario("no second bootstrap", async f => {
  await assert.rejects(f.run("preview", bootstrap), /Bootstrap/);
});

scenario("unpublished tag", async f => {
  f.state.releases.pop();
  await assert.rejects(f.run(), /count mismatch/);
});

scenario("remote tag moved", async f => {
  f.state.tags[0][1] = f.start;
  await assert.rejects(f.run(), /mismatched/);
});

scenario("divergent release history", async f => {
  f.g("switch", "-qc", "other");
  const side = f.commit("feat: side");
  f.g("tag", "v0.2.0");
  f.g("switch", "-q", "master");
  f.state.tags.push(["v0.2.0", side]);
  f.state.releases.push("v0.2.0");
  await assert.rejects(f.run(), /Divergent/);
});

scenario("master advanced during planning", async f => {
  const opts = f.branch("0.1.0", bootstrap);
  let count = 0;
  await assert.rejects(f.run("prepare", opts, () => ++count === 1 ? f.state :
    { ...f.state, master: "b".repeat(40) }), /Stale snapshot/);
  assert.equal(f.read("CHANGELOG.md"), original);
}, null);

scenario("wrong branch or stale base", async f => {
  await assert.rejects(f.run("prepare", { base: f.state.master, candidate: "0.1.1" }), /Wrong branch/);
  await assert.rejects(f.run("prepare", { ...f.branch("0.1.1"), base: f.start }), /stale base/);
});

for (const key of ["branches", "pulls"]) {
  scenario("duplicate proposal in "+key, async f => {
    f.state[key].push(["release/v0.1.1", f.state.master]);
    await assert.rejects(f.run(), /already exists/);
  });
}

scenario("untracked and staged edits survive", async f => {
  f.write("private", "retain");
  await assert.rejects(f.run("preview", bootstrap), /clean master/);
  f.g("add", "private");
  await assert.rejects(f.run("prepare", f.branch("0.1.0", bootstrap)), /Unexpected/);
  assert.equal(f.read("private"), "retain");
  assert.equal(f.read("CHANGELOG.md"), original);
}, null);

scenario("reject unauthorized changes to a committed proposal", async f => {
  const opts = f.branch("0.1.0", bootstrap);
  await f.run("prepare", opts);
  f.write("unexpected", "edit");
  f.commit("chore(release): prepare v0.1.0");
  await assert.rejects(f.run("verify", opts), /Unexpected or incomplete/);
}, null);

scenario("do not overwrite modified candidate", async f => {
  f.advance("fix: change");
  const opts = f.branch("0.1.1");
  await f.run("prepare", opts);
  const changed = f.read("pyproject.toml").replace("0.1.1", "0.1.2");
  f.write("pyproject.toml", changed);
  for (const mode of ["prepare", "verify"]) {
    await assert.rejects(f.run(mode, opts), /Unexpected or incomplete/);
    assert.equal(f.read("pyproject.toml"), changed);
  }
});

scenario("reject prepared but unpublished metadata", async f => {
  f.write("pyproject.toml", f.read("pyproject.toml").replace("0.1.0", "0.1.1"));
  f.advance("chore(release): pending");
  await assert.rejects(f.run(), /Version does not match/);
});

scenario("malformed changelog or duplicate version", async f => {
  f.write("CHANGELOG.md", f.read("CHANGELOG.md")+"## v0.1.0\n");
  f.advance("docs: duplicate");
  await assert.rejects(f.run(), /Malformed changelog/);
});

scenario("rollback on unsafe second file and cleanup", async f => {
  f.advance("fix: rollback");
  const before = f.read("pyproject.toml");
  const opts = f.branch("0.1.1");
  const { linkSync } = await import("node:fs");
  linkSync(join(f.repo, "CHANGELOG.md"), join(f.home, "linked"));
  await assert.rejects(f.run("prepare", opts), /Unsafe target/);
  assert.equal(f.read("pyproject.toml"), before);
});

scenario("unpublished local candidate blocks a second proposal", async f => {
  f.g("branch", "release/v0.1.1");
  await assert.rejects(f.run(), /Conflicting local release branch/);
});

scenario("malformed numeric tag", async f => {
  f.g("tag", "v0.01.1");
  f.state.tags.push(["v0.01.1", f.state.master]);
  f.state.releases.push("v0.01.1");
  await assert.rejects(f.run(), /Invalid or unpublished/);
});
