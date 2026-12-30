import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import config from "../../release.config.mjs";

const [plugin] = config.plugins;
const boundary = "0f88edc7628be7a7f18b6b29ca571357a89fec2e";

function context(version, ...messages) {
  return {
    cwd: process.cwd(),
    logger: { log() {} },
    options: { repositoryUrl: "https://github.com/example/fixture.git" },
    lastRelease: version ? { version, gitTag: `v${version}` } : {},
    commits: messages.map((message, i) => ({ message, hash: String(i + 1).repeat(40) })),
  };
}

test("only protected master analysis and notes are configured", () => {
  assert.deepEqual(Object.keys(config).sort(), ["branches", "dryRun", "plugins", "tagFormat"]);
  assert.deepEqual(config.branches, ["master"]);
  assert.equal(config.tagFormat, "v${version}");
  assert.equal(config.dryRun, true);
  assert.equal(config.plugins.length, 1);
  assert.deepEqual(Object.keys(plugin).sort(), ["analyzeCommits", "generateNotes", "verifyConditions"]);
  const source = readFileSync(new URL("../../release.config.mjs", import.meta.url), "utf8");
  assert.doesNotMatch(source, /process\.env|TOKEN|publishCmd|prepareCmd|child_process/);
  plugin.verifyConditions({}, { options: config });
});

for (const dryRun of [false, undefined, "true", 1]) {
  test(`reject dryRun = ${JSON.stringify(dryRun)}`, () => {
    assert.throws(() => plugin.verifyConditions({}, { options: { dryRun } }), /suspended/);
  });
}

test("no implicit bootstrap or inconsistent previous tag", () => {
  const input = context(null, "feat: first change");
  assert.throws(() => plugin.analyzeCommits({}, input), /Bootstrap/);
  input.lastRelease = { version: "0.1.0", gitTag: "v0.2.0" };
  assert.throws(() => plugin.analyzeCommits({}, input), /matching/);
});

for (const [version, breaking] of [["0.2.0", "minor"], ["1.0.0", "major"]]) {
  const cases = [
    ["fix: repair", "patch"],
    ["feat: add", "minor"],
    ["perf: faster", "patch"],
    ...["docs", "test", "ci", "refactor", "chore", "build", "chore(api-deps)",
      "chore(core-deps)", "revert", "unknown"].map(type => [type + ": routine", null]),
    ["docs(api)!: removed", breaking],
    ["chore(deps): change\n\nBREAKING CHANGE: drop support", breaking],
    ["fix!: replace", breaking],
    ["test: sample\n\nBREAKING-CHANGE: incompatible", breaking],
    ['Revert "fix: old"\n\nThis reverts commit abcdef0.', null],
    [["fix: repair", "feat: add", "ci!: incompatible", "docs: explain"], breaking],
    [["feat: add", "fix: repair"], "minor"],
    ["build(runtime)!: drop an interpreter", breaking],
    ["fix(api): restore a shipped endpoint", "patch"],
    ["revert!: remove a public interface", breaking],
    ["unstructured message", null],
    [[`Revert "feat: change"\n\nThis reverts commit ${"2".repeat(40)}.`, "feat: change"], null],
  ];
  for (const [messages, expected] of cases) {
    test(`${version} / ${[messages].flat().join(" + ").split("\n")[0]} => ${expected}`, async () => {
      const input = context(version, ...[messages].flat());
      assert.equal(await plugin.analyzeCommits({}, input), expected);
    });
  }
}

test("notes include actual changes, links, version and incompatibilities", async () => {
  const input = context("0.1.0", "feat: add votes (#21)", "fix: restore input",
    "perf: reduce queries", "docs(api)!: remove field", "ci: run checks",
    "chore: update\n\nBREAKING CHANGE: new payload");
  input.nextRelease = { version: "0.2.0", gitTag: "v0.2.0" };
  const notes = await plugin.generateNotes({}, input);
  for (const text of ["Features", "Bug fixes", "Performance", "Documentation",
    "Continuous integration", "Maintenance", "v0.1.0...v0.2.0", "add votes",
    "restore input", "reduce queries", "run checks", "github.com/example/fixture/commit/" + "1".repeat(40)]) {
    assert.ok(notes.includes(text), text);
  }
  assert.match(notes, /\[#21\]\(https:\/\/github.com\/example\/fixture\/(issues|pull)\/21\)/);
  const warnings = notes.split("BREAKING CHANGES")[1].split("\n###")[0];
  assert.match(warnings, /remove field/);
  assert.match(warnings, /new payload/);
});

test("first notes require the exclusive template boundary", async () => {
  const input = context(null, "feat: collect episodes");
  input.nextRelease = { version: "0.1.0", gitTag: "v0.1.0" };
  assert.throws(() => plugin.generateNotes({}, input), /boundary/);
  input.lastRelease.gitHead = boundary;
  const notes = await plugin.generateNotes({}, input);
  assert.match(notes, /collect episodes/);
  assert.ok(notes.includes(boundary + "...v0.1.0"));
  assert.doesNotMatch(notes, /initialise repository|template-python-project/);
  input.commits.push({ hash: boundary, message: "chore: initialise repository" });
  assert.throws(() => plugin.generateNotes({}, input), /template history/);
});
