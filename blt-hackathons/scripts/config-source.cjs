// Reads and checks the source of public/js/hackathons-config.js, which issue forms can change.
const assert = require("node:assert/strict");
const vm = require("node:vm");

/** Evaluates `source` in an empty context (no process, no require, no eval) and returns plain data. */
function evaluate(source, expression) {
  const json = vm.runInNewContext(`${source}\n;JSON.stringify(${expression})`, Object.create(null), {
    timeout: 5000,
    contextCodeGeneration: { strings: false, wasm: false },
  });
  if (typeof json !== "string") throw new Error("the config is not plain data");
  return JSON.parse(json);
}

const parseConfig = (source) => evaluate(source, "HACKATHONS_CONFIG");

/** True when `source` evaluates to exactly the `expected` config. */
function matchesConfig(source, expected) {
  try {
    assert.deepEqual(parseConfig(source), expected);
    return true;
  } catch {
    return false;
  }
}

/** Index just past the string, template or comment that starts at `i`, or `i` when none does. */
function skipLiteral(source, i) {
  const two = source.slice(i, i + 2);
  if (two === "//" || two === "/*") {
    const end = source.indexOf(two === "//" ? "\n" : "*/", i + 2);
    return end === -1 ? source.length : end + (two === "//" ? 1 : 2);
  }
  const quote = source[i];
  if (quote !== '"' && quote !== "'" && quote !== "`") return i;
  let j = i + 1;
  while (j < source.length && source[j] !== quote) j += source[j] === "\\" ? 2 : 1;
  return j + 1;
}

/** Position of the first match of `pattern` in `source` from `from` that is code, not text. */
function findCode(source, pattern, from = 0) {
  const sticky = new RegExp(pattern.source, "y");
  for (let i = from; i < source.length; ) {
    const next = skipLiteral(source, i);
    if (next > i) {
      i = next;
      continue;
    }
    sticky.lastIndex = i;
    const match = sticky.exec(source);
    if (match) return { index: i, end: i + match[0].length };
    i++;
  }
  return null;
}

/** Index of the bracket that closes the one before `from`, or -1. */
function closingBracket(source, from) {
  let depth = 1;
  for (let i = from; i < source.length; ) {
    const next = skipLiteral(source, i);
    if (next > i) {
      i = next;
      continue;
    }
    if ("[{(".includes(source[i])) depth++;
    if ("]})".includes(source[i]) && --depth === 0) return i;
    i++;
  }
  return -1;
}

module.exports = { evaluate, parseConfig, matchesConfig, findCode, closingBracket };
