// Frontend build step (used by the CI pipeline): checks the JavaScript compiles, checks every page links only to
// files that exist, then copies public/ to dist/ (what the nginx image serves).
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const src = path.join(__dirname, "public");
const dist = path.join(__dirname, "dist");

execFileSync(process.execPath, ["--check", path.join(src, "app.js")], { stdio: "inherit" });

for (const page of fs.readdirSync(src).filter((f) => f.endsWith(".html"))) {
  const html = fs.readFileSync(path.join(src, page), "utf8");
  for (const [, ref] of html.matchAll(/(?:src|href)="\/([\w.-]+\.(?:js|css))"/g)) {
    if (!fs.existsSync(path.join(src, ref))) throw new Error(`${page} links to missing file ${ref}`);
  }
}

fs.rmSync(dist, { recursive: true, force: true });
fs.cpSync(src, dist, { recursive: true });
console.log(`Frontend built: ${fs.readdirSync(dist).length} files in dist/`);
