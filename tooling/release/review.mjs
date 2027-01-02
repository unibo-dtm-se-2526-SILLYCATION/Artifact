import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { lstatSync, readFileSync, writeFileSync } from "node:fs";
import { isAbsolute, join } from "node:path";
import { pathToFileURL } from "node:url";
import { parseArgs } from "node:util";
import config from "../../release.config.mjs";
import { git, increment, temporary } from "./sandbox.mjs";

const project = "unibo-dtm-se-2526-SILLYCATION/Artifact";
const repositoryUrl = "https://github.com/" + project;
const boundary = "0f88edc7628be7a7f18b6b29ca571357a89fec2e";
const initial = "cfd9c6bb425f0bf2a427ee92b5c6d851c758644a72948002391602111e75d9b6";
const manifest = "pyproject.toml";
const log = "CHANGELOG.md";
const heading = "# Sillycation changelog\n\n## Unreleased\n\n";
const versionTag = /^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const candidate = /^release\//;

function requireState(ok, message) {
  if (!ok) throw new Error(message);
}

// Anonymous public GETs only. Exhaust pagination or fail closed.
async function list(endpoint) {
  const rows = [];
  for (let page = 1; ; page++) {
    const url = new URL(`https://api.github.com/repos/${project}/${endpoint}`);
    url.searchParams.set("page", page);
    url.searchParams.set("per_page", 100);
    const response = await fetch(url, { redirect: "error", signal: AbortSignal.timeout(15000) });
    requireState(response.ok, `Cannot check ${endpoint}: HTTP ${response.status}`);
    const batch = await response.json();
    rows.push(...batch);
    if (batch.length < 100) return rows;
  }
}

async function github() {
  const [branches, tags, releases, pulls] = await Promise.all(
    ["branches", "tags", "releases", "pulls"].map(list));
  return {
    master: branches.find(b => b.name === "master")?.commit.sha,
    branches: branches.filter(b => candidate.test(b.name)).map(b => [b.name, b.commit.sha]),
    tags: tags.map(t => [t.name, t.commit.sha]),
    releases: releases.map(r => {
      requireState(!r.draft && !r.prerelease && r.published_at, "Ambiguous release");
      return r.tag_name;
    }),
    pulls: pulls.filter(p => candidate.test(p.head.ref) || /^chore\(release\):|^release\b/i.test(p.title))
      .map(p => [p.head.ref, p.head.sha]),
  };
}

function history(g, snapshot, base, start) {
  requireState(snapshot.master === base && g("rev-parse", "master") === base, "Stale master");
  requireState(g("rev-parse", "--is-shallow-repository") === "false", "Full history required");
  const chain = g("rev-list", "--first-parent", "--reverse", base).split("\n");
  requireState(chain[1] === start && g("rev-list", "--count", start) === "2",
    "Missing or misplaced template boundary");
  const tags = g("tag", "--list", "--sort=version:refname").split("\n").filter(Boolean);
  requireState(tags.length === snapshot.tags.length && tags.length === snapshot.releases.length,
    "Tag/release count mismatch");
  let previous = 1;
  for (const tag of tags) {
    requireState(versionTag.test(tag) && snapshot.releases.includes(tag), "Invalid or unpublished tag");
    const sha = g("rev-parse", `refs/tags/${tag}^{commit}`);
    const index = chain.indexOf(sha);
    requireState(index > previous && snapshot.tags.some(([t, h]) => t === tag && h === sha),
      "Divergent or mismatched release history");
    previous = index;
  }
  requireState(!tags.length || tags[0] === "v0.1.0", "Missing bootstrap release");
  return { tags, from: chain[previous] };
}

function poetry(home, env, original, next) {
  const python = process.env.RELEASE_PYTHON;
  requireState(python && isAbsolute(python), "Set RELEASE_PYTHON to Poetry's Python");
  const path = join(home, manifest);
  writeFileSync(path, original);
  const version = (...args) => execFileSync(python, ["-I", "-B", "-m", "poetry", "version", ...args],
    { cwd: home, env, timeout: 30000, encoding: "utf8" }).trim();
  const parse = input => execFileSync(python, ["-I", "-B", "-c",
    "import sys,tomllib; print(tomllib.load(sys.stdin.buffer)['tool']['poetry']['version'])"],
    { cwd: home, env, input, timeout: 10000, encoding: "utf8" }).trim();
  const current = parse(original);
  if (!next || next === current) return { current, text: original };
  version(next);
  const text = readFileSync(path, "utf8");
  requireState(text === original.replace(`version = "${current}"`, `version = "${next}"`)
    && parse(text) === next, "Unexpected Poetry changes");
  return { current, text };
}

async function proposal(repo, base, snapshot, opts, start, g, show, home, env) {
  const { tags, from } = history(g, snapshot, base, start);
  const last = tags.at(-1);
  const original = show(base, manifest);
  const prior = show(base, log);
  requireState(!(opts.bootstrap && opts.promote !== undefined) && Boolean(opts.bootstrap) === !last,
    "Bootstrap requires explicit intent and no previous release");
  if (!last) {
    requireState(createHash("sha256").update(prior).digest("hex") === initial,
      "Unexpected bootstrap changelog or existing candidate");
  } else {
    const sections = [...prior.matchAll(/^## (.+)$/gm)].map(m => m[1]);
    requireState(prior.startsWith(heading) && prior === show(from, log) &&
      JSON.stringify(sections) === JSON.stringify(["Unreleased", ...tags.toReversed()]),
    "Malformed changelog or pending release");
  }
  const { current } = poetry(home, env, original);
  requireState("v"+current === (last ?? "v0.1.0"), "Version does not match release");
  if (last) {
    requireState(poetry(home, env, show(from, manifest)).current === current, "Tag metadata mismatch");
  }
  let next;
  if (!last) next = current;
  else if (opts.promote !== undefined) {
    requireState(opts.promote === "1.0.0" && current.startsWith("0."), "Invalid promotion");
    next = opts.promote;
  } else {
    next = await increment(repo, base, last);
    if (!next) return null;
  }
  const tag = "v"+next;
  requireState(versionTag.test(tag) && !tags.includes(tag), "Duplicate or invalid version");
  const raw = g("log", "--format=%H%x00%B", "-z", from+".."+base);
  requireState(raw.length > 0, "Empty release interval");
  const fields = raw.split("\0");
  const commits = [];
  for (let i=0; i<fields.length-1; i+=2) {
    commits.push({ hash: fields[i], message: fields[i+1].trim() });
  }
  // The approved first-notes hook requires the canonical boundary. Only
  // synthetic fixtures have a different second commit in their Git range.
  const generated = await config.plugins[0].generateNotes({}, {
    cwd: repo, logger: { log() {} }, options: { repositoryUrl },
    lastRelease: last ? { version: current, gitTag: last, gitHead: from } : { gitHead: boundary },
    nextRelease: { version: next, gitHead: base }, commits,
  });
  // Drop the writer's wall-clock title. The immutable comparison uses
  // an existing SHA, never a future tag or a fictional publication date.
  const notes = generated.slice(generated.indexOf("\n")+1).trim();
  requireState(/^## /.test(generated) && notes && !/^## /m.test(notes), "Empty or ambiguous notes");
  const comparison = `[Changes](${repositoryUrl}/compare/${last ?? from}...${base})`;
  const section = `## ${tag}\n\nPrepared from ${base}. ${comparison}\n\n${notes}\n\n`;
  const changelog = heading + section + (last ? prior.slice(heading.length) : "");
  const title = `chore(release): prepare ${tag}`;
  const body = `Candidate only. Publication pending review and CI.\n\nBase: ${base}\nPrevious: ${last ?? "none"}\nCandidate: ${tag}\nMode: ${opts.bootstrap ? "bootstrap" : opts.promote ? "explicit promotion" : "ordinary"}\n\n${comparison}\n\n${notes}`;
  return { branch: "release/"+tag, title, body, base, next,
    files: { [manifest]: poetry(home, env, original, next).text, [log]: changelog } };
}

// Review is read-only unless explicitly preparing on the expected branch.
// No branch, commit, tag, remote ref or PR is created by this command.
export async function review(repo, mode, opts, readRemote = github, start = boundary) {
  return temporary(async (home, env) => {
    const raw = (...args) => git(repo, env, ...args);
    const g = (...args) => raw(...args).trim();
    requireState(g("rev-parse", "--show-prefix") === "", "Run at the repository root");
    if (readRemote === github) {
      requireState(g("remote", "get-url", "origin") === repositoryUrl+".git", "Unexpected origin");
    }
    const show = (rev, path) => raw("show", rev+":"+path);
    const base = g("rev-parse", "refs/heads/master");
    const head = g("rev-parse", "HEAD");
    const branch = g("branch", "--show-current");
    const status = () => raw("status", "--porcelain=v1", "--untracked-files=all", "-z");
    const before = status();
    const clean = !before;
    const verify = mode === "verify";
    const preview = mode === "preview";
    requireState(preview || verify || mode === "prepare", "Unknown operation");
    if (preview) {
      requireState(clean && branch === "master" && !opts.base && !opts.candidate, "Preview requires clean master");
    } else {
      requireState(opts.base === base && versionTag.test("v"+opts.candidate) &&
        branch === "release/v"+opts.candidate, "Wrong branch, candidate or stale base");
    }
    const local = g("for-each-ref", "--format=%(refname:short)", "refs/heads/release/");
    requireState(!local || (!preview && local === branch), "Conflicting local release branch");
    const committed = head !== base;
    requireState(!committed || (verify && clean && g("show", "-s", "--format=%P", head) === base),
      "Unexpected commit history");
    const remote = await readRemote();
    for (const refs of [remote.branches, remote.pulls]) {
      requireState(!refs.length || (verify && committed && refs.length === 1 &&
        refs[0][0] === branch && refs[0][1] === head), "Release branch or PR already exists");
    }
    const plan = await proposal(repo, base, remote, opts, start, g, show, home, env);
    if (!plan) {
      requireState(clean && preview, "No release warranted");
      return null;
    }
    requireState(preview || opts.candidate === plan.next, "Unexpected candidate version");
    const expected = Object.entries(plan.files).filter(([name, text]) => text !== show(base, name));
    const read = name => {
      const file = join(repo, name);
      const info = lstatSync(file);
      requireState(info.isFile() && info.nlink === 1 && !(info.mode & 0o111), "Unsafe target");
      return readFileSync(file, "utf8");
    };
    function matches() {
      const changed = raw("diff", "--name-only", "-z", base, "--").split("\0").filter(Boolean);
      return changed.length === expected.length &&
        expected.every(([name]) => changed.includes(name)) &&
        Object.entries(plan.files).every(([name,text]) => read(name) === text) &&
        !raw("ls-files", "--others", "--exclude-standard") &&
        !raw("diff", "--cached", "--name-only");
    }
    requireState(JSON.stringify(remote) === JSON.stringify(await readRemote()) &&
      g("rev-parse", "HEAD") === head && g("rev-parse", "refs/heads/master") === base &&
      g("branch", "--show-current") === branch && status() === before, "Stale snapshot");
    history(g, remote, base, start);
    if (verify || !clean) {
      requireState(matches(), "Unexpected or incomplete candidate changes");
    } else if (!preview) {
      const written = [];
      try {
        for (const [name,text] of expected) {
          requireState(read(name) === show(base, name), "Unexpected target changes");
          writeFileSync(join(repo,name), text);
          written.push([name,text]);
        }
        requireState(matches(), "Unexpected prepared diff");
      } catch (error) {
        for (const [name,text] of written) {
          if (read(name) === text) writeFileSync(join(repo,name), show(base,name));
        }
        throw error;
      }
    }
    const { branch: target, title, body, next } = plan;
    return { base, next, branch: target, title, body };
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { values, positionals } = parseArgs({ allowPositionals: true, options: {
    bootstrap: { type: "boolean" }, promote: { type: "string" },
    base: { type: "string" }, candidate: { type: "string" },
  } });
  requireState(positionals.length <= 1, "Use a single operation");
  // Core subprocesses may merge process.env into their explicit context.
  // Sanitize the CLI process too, without changing the caller's shell.
  const result = await temporary(async (_, env) => {
    const python = process.env.RELEASE_PYTHON;
    for (const key of Object.keys(process.env)) delete process.env[key];
    Object.assign(process.env, env);
    if (python) process.env.RELEASE_PYTHON = python;
    return review(process.cwd(), positionals[0] ?? "preview", values);
  });
  console.log(result ? JSON.stringify(result, null, 2) : "No release warranted");
}
