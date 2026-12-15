#!/usr/bin/env node
// Re-runnable check of the HolyC subset interpreter (holyc-core.js).
//   node scripts/check-holyc.js
// Each case is a HolyC program with either an expected output, or an equivalent C program: the C program is compiled
// with gcc and the two outputs must match exactly. That checks the arithmetic, wrap-around, division, shifts and
// formatting against a real compiler. Programs the interpreter must refuse are checked for a clear error message.
// This verifies the interpreter against C semantics; it does not (and cannot here) verify it against TempleOS.
const fs = require("fs"), os = require("os"), path = require("path"), cp = require("child_process");
const HC = require(path.join(__dirname, "..", "_src", "assets", "holyc-core.js"));

const C_HEAD = "#include <stdio.h>\n#include <stdint.h>\n#include <math.h>\n#include <string.h>\ntypedef long long I64; typedef unsigned char U8; typedef double F64;\n";
const cases = [
  { name: "hello", hc: '"Hello, world!\\n";', expect: "Hello, world!\n" },
  { name: "print format", hc: 'Print("%s has %d letters\\n", "HolyC", 5);', expect: "HolyC has 5 letters\n" },
  { name: "arithmetic", hc: 'I64 x = 6 * 7; "%d %d %d %d\\n", x, x / 5, x % 5, -x / 5;', c: 'I64 x = 6 * 7; printf("%lld %lld %lld %lld\\n", x, x/5, x%5, -x/5);' },
  { name: "negative modulo and division", hc: '"%d %d %d %d\\n", -7 / 2, -7 % 3, 7 / -2, 7 % -3;', c: 'printf("%lld %lld %lld %lld\\n", (I64)-7/2, (I64)-7%3, (I64)7/-2, (I64)7%-3);' },
  { name: "U8 wraps", hc: 'U8 a = 250; a += 10; "%d\\n", a; U8 b = 0; b--; "%d\\n", b;', c: 'U8 a = 250; a += 10; printf("%d\\n", a); U8 b = 0; b--; printf("%d\\n", b);' },
  { name: "I64 wraps", hc: 'I64 big = 9223372036854775807; big++; "%d\\n", big;', c: 'I64 big = 9223372036854775807LL; big = (I64)((unsigned long long)big + 1ULL); printf("%lld\\n", big);' },
  { name: "bit operations", hc: '"%d %d %d %d %d\\n", 12 & 10, 12 | 10, 12 ^ 10, 1 << 10, 1024 >> 3;', c: 'printf("%d %d %d %d %d\\n", 12&10, 12|10, 12^10, 1<<10, 1024>>3);' },
  { name: "hex and char formats", hc: '"%x %X %c %c\\n", 255, 255, 72, \'i\';', c: 'printf("%llx %llX %c %c\\n", 255LL, 255LL, 72, \'i\');' },
  { name: "width, zero pad, left align", hc: '"[%5d][%-5d][%05d][%+d]\\n", 42, 42, 42, 42;', c: 'printf("[%5lld][%-5lld][%05lld][%+lld]\\n", 42LL, 42LL, 42LL, 42LL);' },
  { name: "floats", hc: 'F64 r = 2.0; "%.4f %.2f %.0f\\n", Sqrt(r), 3.14159, 2.5;', c: 'F64 r = 2.0; printf("%.4f %.2f %.0f\\n", sqrt(r), 3.14159, 2.5);' },
  { name: "int and float mix", hc: 'F64 a = 7 / 2; F64 b = 7 / 2.0; "%.2f %.2f\\n", a, b;', c: 'F64 a = 7 / 2; F64 b = 7 / 2.0; printf("%.2f %.2f\\n", a, b);' },
  { name: "for loop sum", hc: 'I64 s = 0; I64 i; for (i = 1; i <= 100; i++) s += i; "%d\\n", s;', c: 'I64 s = 0; I64 i; for (i = 1; i <= 100; i++) s += i; printf("%lld\\n", s);' },
  { name: "while and break/continue", hc: 'I64 i = 0; while (TRUE) { i++; if (i % 2 == 0) continue; if (i > 9) break; "%d ", i; } "\\n";', c: 'I64 i = 0; while (1) { i++; if (i % 2 == 0) continue; if (i > 9) break; printf("%lld ", i); } printf("\\n");' },
  { name: "do while", hc: 'I64 n = 5; do { "%d ", n; n--; } while (n > 0); "\\n";', c: 'I64 n = 5; do { printf("%lld ", n); n--; } while (n > 0); printf("\\n");' },
  { name: "switch with fall-through", hc: 'I64 i; for (i = 1; i <= 4; i++) { switch (i) { case 1: "one "; case 2: "two "; break; case 3: "three "; break; default: "other "; } } "\\n";', c: 'I64 i; for (i = 1; i <= 4; i++) { switch (i) { case 1: printf("one "); case 2: printf("two "); break; case 3: printf("three "); break; default: printf("other "); } } printf("\\n");' },
  { name: "factorial and recursion", hc: 'I64 Fact(I64 n) { if (n <= 1) return 1; return n * Fact(n - 1); } "%d %d\\n", Fact(10), Fact(20);', c: 'I64 Fact(I64 n){ if (n <= 1) return 1; return n * Fact(n-1);}', main: 'printf("%lld %lld\\n", Fact(10), Fact(20));' },
  { name: "fibonacci", hc: 'I64 Fib(I64 n) { if (n < 2) return n; return Fib(n - 1) + Fib(n - 2); } I64 i; for (i = 0; i < 12; i++) "%d ", Fib(i); "\\n";', c: 'I64 Fib(I64 n){ if (n < 2) return n; return Fib(n-1)+Fib(n-2);}', main: 'I64 i; for (i = 0; i < 12; i++) printf("%lld ", Fib(i)); printf("\\n");' },
  { name: "default arguments", hc: 'I64 Add(I64 a, I64 b = 10) { return a + b; } "%d %d\\n", Add(1), Add(1, 2);', c: 'I64 Add(I64 a, I64 b){ return a+b; }', main: 'printf("%lld %lld\\n", Add(1,10), Add(1,2));' },
  { name: "skipped argument uses the default", hc: 'I64 Vol(I64 w = 2, I64 h = 3, I64 d = 4) { return w * h * d; } "%d %d %d\\n", Vol(), Vol(5), Vol(, , 10);', c: 'I64 Vol(I64 w, I64 h, I64 d){ return w*h*d; }', main: 'printf("%lld %lld %lld\\n", Vol(2,3,4), Vol(5,3,4), Vol(2,3,10));' },
  { name: "call without parentheses", hc: 'U0 Greet() { "Hello from Greet\\n"; } Greet; Greet();', expect: "Hello from Greet\nHello from Greet\n" },
  { name: "array and bubble sort", hc: 'I64 a[5] = {5, 3, 1, 4, 2}; I64 i, j, t; for (i = 0; i < 4; i++) for (j = 0; j < 4 - i; j++) if (a[j] > a[j + 1]) { t = a[j]; a[j] = a[j + 1]; a[j + 1] = t; } for (i = 0; i < 5; i++) "%d ", a[i]; "\\n";', c: 'I64 a[5] = {5,3,1,4,2}; I64 i,j,t; for (i=0;i<4;i++) for (j=0;j<4-i;j++) if (a[j]>a[j+1]) { t=a[j]; a[j]=a[j+1]; a[j+1]=t; } for (i=0;i<5;i++) printf("%lld ", a[i]); printf("\\n");' },
  { name: "strings", hc: 'U8 *s = "TempleOS"; "%d %c %c\\n", StrLen(s), s[0], s[StrLen(s) - 1];', c: 'const char *s = "TempleOS"; printf("%d %c %c\\n", (int)strlen(s), s[0], s[strlen(s)-1]);' },
  { name: "classes", hc: 'class Point { I64 x; I64 y; }; Point p; p.x = 3; p.y = 4; "%d\\n", p.x * p.x + p.y * p.y;', c: 'typedef struct { I64 x; I64 y; } Point; Point p; p.x = 3; p.y = 4; printf("%lld\\n", p.x*p.x+p.y*p.y);' },
  { name: "ternary and logic", hc: 'I64 x = 5; "%d %d %d %d\\n", x > 3 ? 100 : 200, !x, x && 0, x || 0;', c: 'I64 x = 5; printf("%lld %d %d %d\\n", x > 3 ? 100LL : 200LL, !x, x && 0, x || 0);' },
  { name: "primes up to 30", hc: 'I64 n, d; for (n = 2; n <= 30; n++) { Bool p = TRUE; for (d = 2; d * d <= n; d++) if (n % d == 0) { p = FALSE; break; } if (p) "%d ", n; } "\\n";', c: 'I64 n,d; for (n=2;n<=30;n++){ int p=1; for(d=2;d*d<=n;d++) if(n%d==0){p=0;break;} if(p) printf("%lld ", n);} printf("\\n");' },
  { name: "#define", hc: '#define SIZE 4\nI64 i, s = 0; for (i = 0; i < SIZE; i++) s += i * i; "%d\\n", s;', c: '#define SIZE 4\nI64 i, s = 0; for (i = 0; i < SIZE; i++) s += i * i; printf("%lld\\n", s);' },
  { name: "multi-line comments and escapes", hc: '/* a comment\n spanning lines */\n"tab:\\t|quote:\\"|percent:%%\\n"; // trailing', c: 'printf("tab:\\t|quote:\\"|percent:%%\\n");' },
  { name: "casts and wrap", hc: 'I64 big = 300; "%d %d\\n", (U8)big, (I8)200;', c: 'I64 big = 300; printf("%d %d\\n", (U8)big, (signed char)200);' },
  { name: "string #define", hc: '#define NAME "Terry"\n"%s\\n", NAME;', expect: "Terry\n" },
  { name: "numeric #define", hc: '#define LIMIT 7\n"%d\\n", LIMIT * 2;', c: '#define LIMIT 7\nprintf("%lld\\n", (I64)LIMIT * 2);' },
  { name: "huge float with %.2f", hc: '"%.2f\\n", 1e21;', c: 'printf("%.2f\\n", 1e21);' },
  { name: "negative zero and tiny negatives", hc: '"%.2f %.2f %.0f\\n", -0.0, -0.001, -0.4;', c: 'printf("%.2f %.2f %.0f\\n", -0.0, -0.001, -0.4);' },
  { name: "space flag", hc: '"[% d][% d]\\n", 42, -42;', c: 'printf("[% lld][% lld]\\n", 42LL, -42LL);' },
  { name: "unsigned printed with %u", hc: 'U64 big = 0xFFFFFFFFFFFFFFFF; "%u\\n", big;', c: 'unsigned long long big = 0xFFFFFFFFFFFFFFFFULL; printf("%llu\\n", big);' },
  { name: "output is cut at exactly the limit", hc: 'I64 i; for (i = 0; i < 5000; i++) "ab";', expectErrorPrefixLen: 8000 },
  { name: "compound assignment", hc: 'I64 x = 10; x += 5; x -= 3; x *= 2; x /= 4; x %= 4; x <<= 3; x >>= 1; x |= 1; x &= 7; x ^= 2; "%d\\n", x;', c: 'I64 x = 10; x += 5; x -= 3; x *= 2; x /= 4; x %= 4; x <<= 3; x >>= 1; x |= 1; x &= 7; x ^= 2; printf("%lld\\n", x);' },
];
// programs the interpreter must refuse, with a message that mentions this text
const refuse = [
  ['I64 x = 1 / 0; "%d\\n", x;', "Divide by zero"], ['"%d\\n", y;', "'y' is not defined"], ['Foo;', "not defined"], ['I64 a[3]; a[5] = 1;', "outside the array"],
  ['while (TRUE) { }', "too many steps"], ['"%d\\n", "text";', "needs an integer"], ['"%d\\n";', "more arguments"], ['"%d\\n", 1, 2;', "More arguments"],
  ['I64 *p;', "Pointers"], ['asm { }', "not supported"], ['"unterminated', "never closed"], ['I64 F(I64 n) { return F(n + 1); } F(0);', "nested too deeply"],
  ['#define NAME "Terry"\n"%s\\n", NAME', "Expected"], ['#define ADD(a, b) a + b', "single value"], ['#define X 3 + 4', "single value"],
  ['I64 x = 123456789012345678901234567890;', "does not fit in 64 bits"], ['I64 x = 1; I64 x = 2;', "already declared"],
  ['I64 i; for (i = 0; i < 100000; i++) { I64 a[100000]; }', "Too much memory"], ['int x = 5;', "no 'int' type; use I64"], ['float f;', "use F64"], ['char *s;', "use U8"],
  ['print("hi");', "Did you mean Print"], ['I64 count = 1; "%d\\n", Count;', "Did you mean count"],
  ['@', "Unexpected character"], ['U0 x;', "cannot hold"], ['I64 Add(I64 a, I64 b) { return a + b; } Add(1);', "has no default"], ['#include "x.HC"', "not supported"],
];

let bad = 0, compared = 0;
const gcc = (() => { try { cp.execSync("gcc --version", { stdio: "ignore" }); return true; } catch (e) { return false; } })();
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "hccheck-"));
cases.forEach((c, i) => {
  if (c.expectErrorPrefixLen) { const rr = HC.run(c.hc); if (rr.ok || rr.out.length !== c.expectErrorPrefixLen || !/Output limit/.test(rr.error)) { bad++; console.log("FAIL", c.name, "=> out length", rr.out.length, rr.error); } return; }
  const r = HC.run(c.hc);
  if (!r.ok) { bad++; console.log("FAIL", c.name, "=> error:", r.error); return; }
  let want = c.expect;
  if (want === undefined && c.c !== undefined) {
    if (!gcc) { console.log("skip (no gcc):", c.name); return; }
    const defs = (c.c.match(/^#define.*$/gm) || []).join("\n"), rest = c.c.replace(/^#define.*$/gm, "");
    const body = c.main !== undefined ? rest + "\nint main(void){ " + c.main + " return 0; }\n" : "int main(void){ " + rest + " return 0; }\n";
    const src = C_HEAD + defs + "\n" + body;
    const f = path.join(tmp, "t" + i + ".c"), exe = path.join(tmp, "t" + i);
    fs.writeFileSync(f, src);
    try { cp.execSync("gcc -O0 -w -o " + exe + " " + f + " -lm", { stdio: "pipe" }); want = cp.execSync(exe, { encoding: "utf8" }); compared++; }
    catch (e) { bad++; console.log("FAIL", c.name, "=> the C translation did not compile or run:", String(e.stderr || e.message).slice(0, 200)); return; }
  }
  if (r.out !== want) { bad++; console.log("FAIL", c.name, "\n  interpreter:", JSON.stringify(r.out), "\n  expected:   ", JSON.stringify(want)); }
});
refuse.forEach(([src, frag]) => {
  const r = HC.run(src);
  if (r.ok || !new RegExp(frag.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i").test(r.error)) { bad++; console.log("FAIL should refuse:", JSON.stringify(src.slice(0, 50)), "=>", r.ok ? "ran" : r.error); }
});
// output is kept when a program fails part-way, and errors carry a line number
const part = HC.run('"first\\n";\n"second\\n";\nI64 x = 1 / 0;'); if (part.ok || part.out !== "first\nsecond\n" || part.line !== 3) { bad++; console.log("FAIL: partial output / line number", JSON.stringify(part)); }
// strict mode (what the site uses for lessons, the playground and the real-code tour): the documented behaviour of HolyC
// that differs from C. Each expectation below is taken from a TempleOS file in source/, named in the case.
{
  const SRC = path.join(__dirname, "..", "source", "tree");
  const read = (f) => fs.readFileSync(path.join(SRC, f), "latin1");
  const S = (src) => HC.run(src, { strict: true });
  const strictCases = [
    // Doc/HolyC.DD:27-33 default args need not be at the end; Test(,3) skips the first
    ["Doc/HolyC.DD:27-33 skipped default argument", 'U0 Test(I64 i=4,I64 j,I64 k=5)\n{\n  Print("%X %X %X\\n",i,j,k);\n}\nTest(,3);', "4 3 5\n"],
    // Doc/HolyC.DD:104-107 chained comparison
    ["Doc/HolyC.DD:104-107 chained comparison", 'I64 age=15; if (13<=age<20) "Teen-ager\\n"; age=30; if (13<=age<20) "no\\n";', "Teen-ager\n"],
    // Compiler/CompilerA.HH:339-356: shifts bind tighter than * and +; & tighter than +
    ["Compiler/CompilerA.HH:339-356 shift binds tighter than +", '"%d\\n", 2 + 3 << 1;', "8\n"],
    ["Compiler/CompilerA.HH:339-356 & binds tighter than +", '"%d\\n", 1 + 6 & 3;', "3\n"],
    ["Compiler/CompilerA.HH:339-356 & binds tighter than ==", '"%d\\n", 4 & 4 == 4;', "1\n"],
    ["Doc/HolyC.DD:57 and Demo/AcctExample/TOS/TOSCfg.HC:8 a cast is written after the value", 'I64 big=300; "%d %d\\n", big(U8), 200(I8);', "44 -56\n"],
    ["Doc/HolyC.DD:190 the power operator", '"%d %d\\n", 2`10, 2`3`2;', "1024 512\n"],
    ["Doc/HolyC.DD:63-75 sub-int access", 'I64 i=0x123456780000DEF0; i.u16[1]=0x9ABC; "%X\\n", i;', "123456789ABCDEF0\n"],
    ["Doc/HolyC.DD:173 a char constant holds several characters (first char is the low byte)", '"%X\\n", \'ABC\'; \'ABC\\n\';', "434241\nABC\n"],
  ];
  strictCases.forEach(([name, src, want]) => { const r = S(src); if (!r.ok || r.out !== want) { bad++; console.log("FAIL strict", name, "=>", r.ok ? JSON.stringify(r.out) : r.error); } });
  [["a prefix cast is not HolyC (Doc/HolyC.DD:57)", 'I64 big=300; "%d\\n", (U8)big;', "written after the value"], ["HolyC has no ?: (Doc/HolyC.DD:192)", '"%d\\n", 1 ? 2 : 3;', "question-colon"], ["HolyC has no continue (Doc/HolyC.DD:234)", 'I64 i; for (i=0;i<3;i++) { continue; }', "no continue"]].forEach(([name, src, frag]) => {
    const r = S(src); if (r.ok || r.error.indexOf(frag) < 0) { bad++; console.log("FAIL strict should refuse:", name, "=>", r.ok ? "ran" : r.error); }
    const lenient = HC.run(src); if (!lenient.ok) { bad++; console.log("FAIL lenient mode should still accept:", name, "=>", lenient.error); }
  });
  // the two switch demos run unchanged, and the sub_switch demo prints what Doc/HolyC.DD:145-146 says it prints
  const sub = S(read("Demo/SubSwitch.HC")), docOut = (read("Doc/HolyC.DD").split("\n")[145] || "").replace(/\$[^$]*\$/g, "").replace(/^>/, "").trim();
  if (!sub.ok || sub.out.trim() !== docOut || docOut !== "Zero [One] Two [Three] Four [Five]") { bad++; console.log("FAIL Demo/SubSwitch.HC: got", JSON.stringify(sub.out), "doc says", JSON.stringify(docOut)); }
  const nc = S(read("Demo/NullCase.HC")); if (!nc.ok || nc.out !== "Zero\nOne\nTwo\nThree\nTen\nEleven\n") { bad++; console.log("FAIL Demo/NullCase.HC:", nc.ok ? JSON.stringify(nc.out) : nc.error); }
  const sia = S(read("Demo/SubIntAccess.HC")); if (!sia.ok || !/q\.u8\[5\]\t\t=00000000000000BA\n/.test(sia.out)) { bad++; console.log("FAIL Demo/SubIntAccess.HC:", sia.ok ? JSON.stringify(sia.out) : sia.error); }
  console.log("strict mode: " + (strictCases.length + 3 + 3) + " documented-behaviour checks run");
}
// HolyC versus C: every pair on the site's comparison page (_src/data/vsc.json). The C is compiled with gcc and run; the HolyC
// is run in strict mode. A pair marked "same" must print the same text, a pair marked otherwise must print different text.
{
  const pairs = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "_src", "data", "vsc.json"), "utf8")).pairs;
  if (!gcc) console.log("skip (no gcc): the HolyC versus C pairs");
  else pairs.forEach((pr, i) => {
    const r = HC.run(pr.hc, { strict: true });
    if (!r.ok) { bad++; console.log("FAIL pair", pr.id, "HolyC did not run:", r.error); return; }
    const body = pr.cmain !== undefined ? pr.c + "\nint main(void){ " + pr.cmain + " return 0; }\n" : "int main(void){ " + pr.c + " return 0; }\n";
    const f = path.join(tmp, "p" + i + ".c"), exe = path.join(tmp, "p" + i);
    fs.writeFileSync(f, C_HEAD + body);
    let want;
    try { cp.execSync("gcc -O0 -w -o " + exe + " " + f + " -lm", { stdio: "pipe" }); want = cp.execSync(exe, { encoding: "utf8" }); }
    catch (e) { bad++; console.log("FAIL pair", pr.id, "the C did not compile or run:", String(e.stderr || e.message).slice(0, 200)); return; }
    if (pr.same ? r.out !== want : r.out === want) { bad++; console.log("FAIL pair", pr.id, "HolyC", JSON.stringify(r.out), "C", JSON.stringify(want), pr.same ? "(should be equal)" : "(should differ)"); }
  });
  console.log("HolyC versus C: " + pairs.length + " pairs checked against gcc");
}
// fuzz: run() must return, never throw, and never hang, for random and mutated programs
{ let seed = 12345; const rnd = (n) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % n; };
  const alphabet = ' \n"%d;{}()[]=+-*/<>!&|^~?:,.#\'abcXYZ_019$@\\';
  const t0 = Date.now(); let threw = 0;
  for (let i = 0; i < 400; i++) { let src = ""; const len = rnd(60); for (let j = 0; j < len; j++) src += alphabet[rnd(alphabet.length)];
    if (i % 2) { const base = cases[rnd(cases.length)].hc || "";  const k = rnd(Math.max(1, base.length)); src = base.slice(0, k) + src.slice(0, 8) + base.slice(k + rnd(4)); }
    try { const r = HC.run(src); if (typeof r.ok !== "boolean") throw new Error("no ok flag"); } catch (e) { threw++; console.log("FAIL: run() threw for", JSON.stringify(src.slice(0, 60)), e.message); } }
  if (threw) bad++; if (Date.now() - t0 > 20000) { bad++; console.log("FAIL: fuzz was too slow"); } }
fs.rmSync(tmp, { recursive: true, force: true });
console.log(bad ? `${bad} FAILURE(S)` : `ok: ${cases.length} programs ran correctly (${compared} compared with gcc-compiled C, the rest against fixed expected output), ${refuse.length} bad programs refused with a clear message, 400 fuzzed programs never threw, partial output and line numbers kept`);
process.exit(bad ? 1 : 0);
