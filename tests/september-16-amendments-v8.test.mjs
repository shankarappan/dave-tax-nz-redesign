import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { archiveArticles, articles } from "../src/articles.js";

const readPage = (path) => readFile(new URL(`../dist/client/${path}`, import.meta.url), "utf8");


const ids = [
  "can-ird-arrest-me-at-the-border-over-my-student-loan",
  "i-live-in-australia-and-my-nz-student-loan-has-doubled-what-can-i-do",
  "student-loan-border-arrest",
  "overseas-student-loan-default-deal",
];
test("archived student-loan articles explain warrants and link directly to contact", async () => {
  for (const slug of ids) {
    const article = articles.find((item) => item.slug === slug);
    const html = await readPage("articles-media/" + slug + "/index.html");
    for (const output of [article.contentHtml, html]) {
      assert.match(output, /href="\/#contact">contact (?:Dave|me)/i);
      assert.match(output, /DLM5991316/);
      assert.doesNotMatch(output, /guaranteed safe passage|to guarantee safe passage|arrange a safe passage agreement|arrests are becoming more frequent|href="\/book-a-consultation\/">davetaxnz\.nz\/book-a-consultation/i);
    }
  }
  assert.match(articles.find((item) => item.slug === ids[1]).contentHtml, /contact and identity details, not income/);
  assert.match(await readPage("index.html"), /\bid="contact"/);
});


test("requested podcast pages link Related information to DaveTax contact", async () => {
  const slugs = [
    "three-news-student-loan-reform-dave-ananth",
    "student-loan-airport-arrest-warrants",
  ];

  for (const slug of slugs) {
    const article = articles.find((item) => item.slug === slug);
    assert.match(article.contentHtml, /href="\/#contact">Contact Dave<\/a>/);
    assert.doesNotMatch(article.contentHtml, />Contact Meridian Partners<\/a>/);

    const outputPath = slug === "student-loan-airport-arrest-warrants"
      ? "student-loan-airport-arrest-warrants/index.html"
      : `articles-media/${slug}/index.html`;
    const html = await readPage(outputPath);
    assert.match(html, /href="\/#contact">Contact Dave<\/a>/);
  }
});

test("archive orders all publication types by original date", async () => {
  for (let i = 1; i < archiveArticles.length; i++) {
    assert.ok(archiveArticles[i - 1].isoDate >= archiveArticles[i].isoDate);
  }
  const archive = await readPage("articles-media/index.html");
  const dates = [...archive.matchAll(/<time dateTime="([^"]+)"/g)].map(match => match[1]);
  assert.ok(dates.length > 30);
  assert.equal(dates[0], archiveArticles[0].isoDate);
  for (let i = 1; i < dates.length; i++) assert.ok(dates[i - 1] >= dates[i]);
});
