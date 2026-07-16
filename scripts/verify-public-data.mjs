import { readdir, readFile, stat } from "node:fs/promises";
import { extname, join, resolve } from "node:path";

const repositoryRoot = resolve(import.meta.dirname, "..");
const dataDirectory = join(repositoryRoot, "apps", "web", "static", "data");
const tricksPath = join(dataDirectory, "tricks.json");
const mediaDirectory = join(dataDirectory, "media", "loj");

const errors = [];

let parsed;
try {
  parsed = JSON.parse(await readFile(tricksPath, "utf8"));
} catch (error) {
  const detail = error instanceof Error ? error.message : String(error);
  fail(
    `Could not read ${relative(tricksPath)}: ${detail}. ` +
      "Run `pnpm run build:data`, then commit apps/web/static/data.",
  );
}

if (!Array.isArray(parsed)) {
  fail(`${relative(tricksPath)} must contain a JSON array.`);
}

if (parsed.length === 0) {
  errors.push(`${relative(tricksPath)} must contain at least one trick.`);
}

const tricks = parsed;
const tricksById = new Map();

for (const [index, value] of tricks.entries()) {
  const location = `tricks[${index}]`;
  if (!isRecord(value)) {
    errors.push(`${location} must be an object.`);
    continue;
  }

  const { id, title, source_url: sourceUrl, prerequisites } = value;

  if (typeof id !== "string" || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)) {
    errors.push(`${location}.id must be a non-empty kebab-case identifier.`);
    continue;
  }

  if (tricksById.has(id)) {
    errors.push(`${location}.id duplicates "${id}".`);
  } else {
    tricksById.set(id, value);
  }

  if (typeof title !== "string" || title.trim() === "") {
    errors.push(`${location}.title must be a non-empty string.`);
  }

  if (!isHttpUrl(sourceUrl)) {
    errors.push(`${location}.source_url must be an HTTP(S) URL.`);
  }

  if (!Array.isArray(prerequisites) || prerequisites.some((item) => typeof item !== "string")) {
    errors.push(`${location}.prerequisites must be an array of string IDs.`);
  }
}

for (const [id, trick] of tricksById) {
  const prerequisites = Array.isArray(trick.prerequisites) ? trick.prerequisites : [];

  for (const prerequisiteId of prerequisites) {
    if (prerequisiteId === id) {
      errors.push(`Trick "${id}" lists itself as a prerequisite.`);
    } else if (!tricksById.has(prerequisiteId)) {
      errors.push(`Trick "${id}" references missing prerequisite "${prerequisiteId}".`);
    }
  }

  const mediaPath = join(mediaDirectory, `${id}.mp4`);
  try {
    const metadata = await stat(mediaPath);
    if (!metadata.isFile() || metadata.size === 0) {
      errors.push(`${relative(mediaPath)} must be a non-empty regular file.`);
    }
  } catch {
    errors.push(`${relative(mediaPath)} is missing.`);
  }
}

try {
  const mediaFiles = await readdir(mediaDirectory);
  const forbiddenExtensions = new Set([".gif", ".webm", ".png"]);

  for (const filename of mediaFiles) {
    const extension = extname(filename).toLowerCase();
    if (forbiddenExtensions.has(extension)) {
      errors.push(
        `${relative(join(mediaDirectory, filename))} is a legacy production artefact; ` +
          "only MP4 animation files should be deployed.",
      );
    }
  }
} catch {
  errors.push(`${relative(mediaDirectory)} is missing.`);
}

findPrerequisiteCycles(tricksById, errors);

if (errors.length > 0) {
  console.error("Public data verification failed:");
  for (const error of errors.toSorted()) {
    console.error(`- ${error}`);
  }
  process.exit(1);
}

console.log(`Verified ${tricksById.size} tricks and MP4 animation files.`);

function findPrerequisiteCycles(trickMap, output) {
  const visited = new Set();
  const active = new Set();
  const path = [];

  function visit(id) {
    if (active.has(id)) {
      const cycleStart = path.indexOf(id);
      const cycle = [...path.slice(cycleStart), id];
      output.push(`Prerequisite cycle detected: ${cycle.join(" -> ")}.`);
      return;
    }

    if (visited.has(id)) {
      return;
    }

    visited.add(id);
    active.add(id);
    path.push(id);

    const trick = trickMap.get(id);
    const prerequisites = Array.isArray(trick?.prerequisites) ? trick.prerequisites : [];
    for (const prerequisiteId of prerequisites) {
      if (trickMap.has(prerequisiteId)) {
        visit(prerequisiteId);
      }
    }

    path.pop();
    active.delete(id);
  }

  for (const id of trickMap.keys()) {
    visit(id);
  }
}

function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isHttpUrl(value) {
  if (typeof value !== "string") {
    return false;
  }

  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:";
  } catch {
    return false;
  }
}

function relative(path) {
  return path.slice(repositoryRoot.length + 1);
}

function fail(message) {
  console.error(message);
  process.exit(1);
}
