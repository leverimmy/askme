import { katex } from "@mdit/plugin-katex";
import MarkdownIt from "markdown-it";
import hljs from "highlight.js/lib/core";
import bash from "highlight.js/lib/languages/bash";
import cpp from "highlight.js/lib/languages/cpp";
import javascript from "highlight.js/lib/languages/javascript";
import json from "highlight.js/lib/languages/json";
import python from "highlight.js/lib/languages/python";
import sql from "highlight.js/lib/languages/sql";
import typescript from "highlight.js/lib/languages/typescript";

const languages = { bash, cpp, javascript, json, python, sql, typescript };
for (const [name, language] of Object.entries(languages)) {
  hljs.registerLanguage(name, language);
}

function highlight(source, language) {
  if (!language || !hljs.getLanguage(language)) return "";
  return hljs.highlight(source, { language, ignoreIllegals: true }).value;
}

export function renderMarkdown(source) {
  // A new macro dictionary per document keeps user-defined LaTeX commands local.
  const md = new MarkdownIt({ html: false, breaks: true, highlight });
  md.use(katex, {
    trust: false,
    throwOnError: false,
    maxExpand: 300,
    maxSize: 10,
    macros: {},
  });
  // Do not automatically fetch images embedded by anonymous visitors.
  md.disable("image");
  md.validateLink = (url) => /^https?:\/\//i.test(url);
  md.renderer.rules.link_open = (tokens, index, options, env, renderer) => {
    const link = tokens[index];
    link.attrSet("rel", "nofollow noopener noreferrer ugc");
    link.attrSet("target", "_blank");
    return renderer.renderToken(tokens, index, options);
  };
  return md.render(source);
}

export function renderInto(node, source) {
  try {
    node.innerHTML = renderMarkdown(source);
  } catch {
    node.textContent = source;
  }
}
