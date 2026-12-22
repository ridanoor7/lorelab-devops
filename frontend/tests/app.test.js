// Frontend unit tests (Node's built-in test runner, no extra packages): run with `npm test`.
const test = require("node:test");
const assert = require("node:assert");
const { escapeHtml, worldCard } = require("../public/app.js");

test("escapeHtml stops HTML/script injection", () => {
  assert.strictEqual(escapeHtml('<script>alert("x")</script>'), "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;");
  assert.strictEqual(escapeHtml(null), "");
});

test("a world card links to its detail page and escapes the name", () => {
  const html = worldCard({ id: 7, name: "<b>Elarion</b>", genre: "High Fantasy", description: "d", characters: 2 });
  assert.match(html, /href="\/world\.html\?id=7"/);
  assert.match(html, /&lt;b&gt;Elarion&lt;\/b&gt;/);
  assert.match(html, /2 characters/);
});
