import { analyzeCommits } from "@semantic-release/commit-analyzer";
import { generateNotes } from "@semantic-release/release-notes-generator";

const preset = "conventionalcommits";
const templateBoundary = "0f88edc7628be7a7f18b6b29ca571357a89fec2e";
const types = [
  ["feat", "Features"],
  ["fix", "Bug fixes"],
  ["perf", "Performance"],
  ["docs", "Documentation"],
  ["test", "Tests"],
  ["ci", "Continuous integration"],
  ["build", "Build"],
  ["refactor", "Refactoring"],
  ["chore", "Maintenance"],
  ["revert", "Reverts"],
].map(([type, section]) => ({ type, section }));

// The first release needs a reviewed bootstrap. Core would select 1.0.0.
function breakingIncrement({ version, gitTag }) {
  if (!version) throw new Error("No previous release. Bootstrap requires review.");
  if (
    !/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(version) ||
    gitTag !== `v${version}`
  ) {
    throw new Error("Expected a matching vMAJOR.MINOR.PATCH release tag.");
  }
  return version.startsWith("0.") ? "minor" : "major";
}

const analysis = {
  verifyConditions(_, { options }) {
    if (options.dryRun !== true) throw new Error("Publication is suspended.");
  },

  analyzeCommits(_, context) {
    const releaseRules = [
      // Match everything first to suppress default rules, including revert.
      // Subsequent positive matches compete by release rank.
      { release: false },
      { type: "fix", release: "patch" },
      { type: "perf", release: "patch" },
      { type: "feat", release: "minor" },
      { breaking: true, release: breakingIncrement(context.lastRelease) },
    ];
    return analyzeCommits({ preset, releaseRules }, context);
  },

  generateNotes(_, context) {
    const { lastRelease, commits } = context;
    if (!lastRelease.version && lastRelease.gitHead !== templateBoundary) {
      throw new Error("First notes require the reviewed template boundary.");
    }
    if (commits.some(({ hash }) => hash === templateBoundary)) {
      throw new Error("The commit range includes template history.");
    }
    return generateNotes({ preset, presetConfig: { types } }, context);
  },
};

export default {
  branches: ["master"],
  tagFormat: "v${version}",
  dryRun: true,
  plugins: [analysis],
};
