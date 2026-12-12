/*
 * Reads a tests file and a page model as text, and says what is in the wrong place (playwright-page-model quest).
 *
 * This file opens nothing and runs nothing. Its checks are tools/page-model-logic-check.ts.
 *
 * The two rules it holds the files to:
 *   A TESTS FILE finds nothing on the page itself. Finding is the model's business.
 *   THE MODEL checks nothing. Saying what should be true is a test's business.
 *
 * It reads text, not meaning. It knows the ways Playwright finds things, narrows them and acts on them by their
 * names, and what a selector written as text usually looks like. A name it has never heard of, or one put together
 * from pieces while the test runs, gets past it.
 */

/** The code with its comments blanked out, line numbers kept. Text inside quotes is left as it is. */
export function withoutComments(code: string): string {
  let out = "";
  let index = 0;
  let quote: string | null = null;
  while (index < code.length) {
    const char = code[index];
    const next = code[index + 1];
    if (quote) {
      out += char;
      if (char === "\\") {
        out += next ?? "";
        index += 2;
        continue;
      }
      if (char === quote) quote = null;
      index += 1;
    } else if (char === '"' || char === "'" || char === "`") {
      quote = char;
      out += char;
      index += 1;
    } else if (char === "/" && next === "/") {
      while (index < code.length && code[index] !== "\n") index += 1;
    } else if (char === "/" && next === "*") {
      const end = code.indexOf("*/", index + 2);
      const stop = end === -1 ? code.length : end + 2;
      out += code.slice(index, stop).replace(/[^\n]/g, "");
      index = stop;
    } else {
      out += char;
      index += 1;
    }
  }
  return out;
}

/** The ways Playwright finds something on a page. */
export const FINDERS = ["getByRole", "getByLabel", "getByText", "getByTestId", "getByPlaceholder", "getByAltText", "getByTitle", "locator", "frameLocator", "$", "$$", "$eval", "$$eval", "waitForSelector", "querySelector", "querySelectorAll"];

// Text that reads as a CSS or XPath selector, wherever it sits in the text: "#id", ".class", "tag[attr=...]",
// "tag.class", "text=...", "//path", "a > b". Each must start the text or follow a space, so that a full stop inside
// a sentence, or the dot of ${customer.name}, is not taken for one.
const SELECTOR_SHAPES = [
  /(?:^|\s)[#.][A-Za-z_][\w-]*/,
  /(?:^|\s)[a-z][\w-]*\[[^\]]+\]/,
  /(?:^|\s)[a-z][\w-]*[.#][A-Za-z_][\w-]*(?:\s|$)/,
  /(?:^|\s)(?:text|css|xpath|id|data-testid)=/,
  /(?:^|\s)\/\/[a-z*]/,
  /(?:^|\s)[a-z][\w-]*\s>\s[a-z]/,
];

/** Ways of narrowing a locator: picking one of several by position, or by what it holds. */
const NARROWINGS = [/\.nth\s*\(/, /\.first\s*\(\s*\)/, /\.last\s*\(\s*\)/, /\.filter\s*\(\s*\{/, /\.or\s*\(/, /\.and\s*\(/];

/** What a hand does to a page. In a tests file these belong behind an action of the model. */
export const HAND_ACTIONS = ["click", "dblclick", "fill", "press", "pressSequentially", "type", "selectOption", "check", "uncheck", "hover", "tap", "focus", "dragTo", "setInputFiles", "dispatchEvent", "evaluate"];

/** The pieces of text written in quotes on one line of code, with anything inside ${...} taken out. */
function quotedTexts(line: string): string[] {
  return [...line.matchAll(/(["'`])((?:\\.|(?!\1).)*)\1/g)].map((match) => match[2].replace(/\$\{[^}]*\}/g, "x"));
}

const looksLikeSelector = (text: string) => SELECTOR_SHAPES.some((shape) => shape.test(text));

/**
 * What a tests file does that is the model's business. Each problem names its line.
 *
 * One file is allowed to name the page: the one that hands the page to the model, so that tests never hold it. It is
 * still not allowed to find anything with it.
 */
export function testsProblems(code: string, { handsOverThePage = false } = {}): string[] {
  const problems: string[] = [];
  withoutComments(code).split("\n").forEach((line, index) => {
    const at = `line ${index + 1}: `;
    for (const finder of FINDERS) {
      const escaped = finder.replace(/\$/g, "\\$");
      if (new RegExp(`\\.${escaped}\\s*\\(`).test(line)) problems.push(`${at}the test finds something on the page itself, with ${finder}(. That belongs in the model.`);
    }
    if (!handsOverThePage && /\bpage\b/.test(line.replace(/(["'`]).*?\1/g, ""))) problems.push(`${at}the test asks for "page". A test uses the model, and the model holds the page.`);
    const bare = line.replace(/(["'`]).*?\1/g, "");
    if (NARROWINGS.some((shape) => shape.test(line))) problems.push(`${at}the test narrows what the model gave it, by position or by what it holds. That is finding, and belongs in the model.`);
    for (const action of HAND_ACTIONS) {
      if (new RegExp(`\\.${action}\\s*\\(`).test(bare)) problems.push(`${at}the test acts on the page itself, with ${action}(. An action belongs in the model, under the name of what a user does.`);
    }
    if (/\[\s*(["'`])page\1\s*\]/.test(line)) problems.push(`${at}the test reaches the page through the model. The model holds the page so that tests do not.`);
    for (const cast of ["as any", "as unknown"]) {
      if (new RegExp(`\\b${cast}\\b`).test(bare)) problems.push(`${at}the test uses "${cast}". That switches off the checks that keep a test out of the model's insides.`);
    }
    if (!/^\s*import\b/.test(line) && quotedTexts(line).some(looksLikeSelector)) problems.push(`${at}text that looks like a selector. That belongs in the model.`);
  });
  return problems;
}

/** The exported classes of the model, and the names of what they offer: methods and getters, not constructors. */
export function modelFacts(code: string): { classes: string[]; actions: string[] } {
  const plain = withoutComments(code);
  const classes = [...plain.matchAll(/^export class (\w+)/gm)].map((match) => match[1]);
  const actions = [...plain.matchAll(/^ {2}(?:async |get )?(\w+)\s*\([^)]*\)\s*(?::[^{]+)?\{/gm)].map((match) => match[1]).filter((name) => name !== "constructor");
  return { classes, actions };
}

// A name that says what is pressed and not what is done: it starts with a verb of the hand, or names a kind of element.
const HAND_VERBS = /^(click|fill|press|type|tap|hover|check|select|focus|dblclick|scroll)(?=[A-Z0-9]|$)/;
const ELEMENT_WORDS = /(Button|Btn|Input|Field|Textbox|Dropdown|Checkbox|Link|Element|Selector|Locator)\d*$/;

/** What the model does that is a test's business, and what is wrong with its shape. */
export function modelProblems(code: string): string[] {
  const problems: string[] = [];
  withoutComments(code).split("\n").forEach((line, index) => {
    const at = `line ${index + 1}: `;
    const bare = line.replace(/(["'`]).*?\1/g, "");
    if (/\bexpect\b/.test(bare)) problems.push(`${at}the model uses expect. A check belongs in a test.`);
    if (/\bassert\b/.test(bare)) problems.push(`${at}the model uses assert. A check belongs in a test.`);
    if (/\bthrow\b/.test(bare)) problems.push(`${at}the model has a throw. Deciding that something is wrong belongs in a test.`);
  });
  const facts = modelFacts(code);
  if (facts.classes.length < 2) problems.push(`the model covers fewer than two screens or components: ${facts.classes.length}.`);
  for (const name of facts.actions) {
    if (HAND_VERBS.test(name) || ELEMENT_WORDS.test(name)) problems.push(`"${name}" is named for an element or for what the hand does, not for what a user does.`);
  }
  return problems;
}
