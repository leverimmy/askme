import assert from "node:assert/strict";
import test from "node:test";
import { renderMarkdown } from "./markdown.js";

test("supports formatted text, lists, tables and highlighted code", () => {
  const html = renderMarkdown(
    "**问**\n\n- example\n\n|x|y|\n|-|-|\n|1|2|\n\n~~~python\nreturn 1\n~~~",
  );
  for (const tag of ["<strong>问</strong>", "<ul>", "<table>", "hljs-keyword"]) {
    assert.ok(html.includes(tag), tag);
  }
});

test("renders inline and display math but leaves code alone", () => {
  const source = "$x$\n\n$$\\int_0^1 x \\, dx$$\n\n~~~\n$plain$\n~~~";
  const html = renderMarkdown(source);
  assert.equal(html.match(/class="katex"/g).length, 2);
  assert.match(html, /katex-display/);
  assert.match(html, /<code>\$plain\$/);
  assert.match(renderMarkdown("$$\na^2 + b^2\n$$"), /katex-display/);
});

test("does not leak macro definitions between anonymous submissions", () => {
  renderMarkdown("$\\gdef\\mysecret{leak}$");
  assert.doesNotMatch(renderMarkdown("$\\mysecret$"), /leak/);
});

test("escapes raw HTML and blocks automatic loads and unsafe links", () => {
  const source = [
    "<script>hi</script>",
    "![x](https://example.org/pixel)",
    "[bad](javascript:alert(1))",
    "$\\includegraphics{https://example.org/math}$",
    "$\\href{javascript:evil}{bad}$",
    "<span hx-get='/login/'>test</span>",
  ].join("\n\n");
  const html = renderMarkdown(source);
  assert.doesNotMatch(html, /<script|<img|href="javascript:|<span hx-get/i);
  assert.match(html, /&lt;script&gt;/);
  assert.match(renderMarkdown("[example](https://example.org)"), /noopener noreferrer/);
});
