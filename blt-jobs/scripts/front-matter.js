const yaml = require("js-yaml");

/**
 * Split a listing into its YAML front matter and Markdown body: {data, content}.
 * Only a plain `---` fence is accepted. Listings come from submissions, so a fence that names
 * another language (`---js`) is an error and is never evaluated.
 */
function parseFrontMatter(source) {
  const text = source.replace(/^\uFEFF/, "");
  if (!text.startsWith("---")) return { data: {}, content: text };
  const match = /^---[ \t]*\r?\n(?:([\s\S]*?)\r?\n)?---[ \t]*(?:\r?\n|$)/.exec(text);
  if (!match) throw new Error("front matter must be YAML between two --- lines");
  const data = yaml.load(match[1] || "") ?? {};
  if (typeof data !== "object" || Array.isArray(data)) {
    throw new Error("front matter must be a YAML mapping");
  }
  return { data, content: text.slice(match[0].length) };
}

module.exports = { parseFrontMatter };
