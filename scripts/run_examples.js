#!/usr/bin/env node
// Run every example on the site through the subset interpreter (strict mode) and record its output in _src/data/outputs.json.
//   node scripts/run_examples.js          write _src/data/outputs.json
//   node scripts/run_examples.js --check  exit 1 if a recorded output differs from a fresh run
// Examples come from: the landing program, the lessons, the language rules, the "Read real code" programs that are run
// (the text is the pinned excerpt of the real file) and the HolyC side of the HolyC versus C pairs. The C side of a pair
// is compiled with gcc and its output recorded too. An example that fails is an error: nothing is published unless it ran.
const fs = require("fs"), os = require("os"), path = require("path"), crypto = require("crypto"), cp = require("child_process");
const HC = require(path.join(__dirname, "..", "_src", "assets", "holyc-core.js"));
const ROOT = path.join(__dirname, "..");
const J = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, "_src", "data", f), "utf8"));
const key = (code) => crypto.createHash("sha1").update(code).digest("hex").slice(0, 16);
const lessons = J("lessons.json").lessons, hero = J("hero.json"), lang = J("language.json"), tour = J("tour.json").programs, vsc = J("vsc.json").pairs;
const excerpts = {}; J("excerpts.json").excerpts.forEach(x => { excerpts[x.id] = x; });
const codes = [hero.code];
lessons.forEach(l => l.blocks.forEach(b => codes.push(b.code)));
lang.groups.forEach(g => g.rules.forEach(r => { if (r.code) codes.push(r.code); }));
tour.forEach(p => { if (p.run) codes.push(excerpts[p.run].text); });
vsc.forEach(p => codes.push(p.hc));
const out = { interpreter: "holyc-core.js, strict mode (a subset of HolyC; not TempleOS)", examples: {}, c: {} };
let bad = 0;
codes.forEach(code => { const r = HC.run(code, { strict: true }); if (!r.ok) { bad++; console.log("EXAMPLE FAILED:\n" + code + "\n  => " + r.error); } out.examples[key(code)] = { out: r.out }; });
if (bad) process.exit(1);
// the C side of each pair, compiled and run with gcc
const file = path.join(ROOT, "_src", "data", "outputs.json");
const old = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : {};
let gcc = false; try { cp.execSync("gcc --version", { stdio: "ignore" }); gcc = true; } catch (e) { /* none */ }
if (gcc) {
  const C_HEAD = "#include <stdio.h>\n#include <stdint.h>\n#include <math.h>\n#include <string.h>\ntypedef long long I64; typedef unsigned char U8; typedef double F64;\n";
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "hcvsc-"));
  vsc.forEach((pr, i) => {
    const body = pr.cmain !== undefined ? pr.c + "\nint main(void){ " + pr.cmain + " return 0; }\n" : "int main(void){ " + pr.c + " return 0; }\n";
    const f = path.join(tmp, "p" + i + ".c"), exe = path.join(tmp, "p" + i);
    fs.writeFileSync(f, C_HEAD + body);
    cp.execSync("gcc -O0 -w -o " + exe + " " + f + " -lm", { stdio: "pipe" });
    out.c[pr.id] = { out: cp.execSync(exe, { encoding: "utf8" }), compiler: cp.execSync("gcc --version", { encoding: "utf8" }).split("\n")[0] };
  });
  fs.rmSync(tmp, { recursive: true, force: true });
} else out.c = old.c || {};
if (process.argv.includes("--check")) {
  const a = JSON.parse(JSON.stringify(old)), b = JSON.parse(JSON.stringify(out));
  Object.values(a.c || {}).forEach(v => { delete v.compiler; }); Object.values(b.c || {}).forEach(v => { delete v.compiler; });
  if (JSON.stringify(a) !== JSON.stringify(b)) { console.log("stale: recorded outputs differ from a fresh run"); process.exit(1); }
  console.log(`ok: ${codes.length} examples match a fresh run${gcc ? "" : " (no gcc: the C outputs were not re-run)"}`);
} else { fs.writeFileSync(file, JSON.stringify(out, null, 1) + "\n"); console.log(`recorded ${codes.length} example outputs and ${Object.keys(out.c).length} C outputs`); }
