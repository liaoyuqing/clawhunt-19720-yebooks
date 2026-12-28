import { describe, expect, it } from "vitest";

import { bookMatches, buildBooksQuery, type Book } from "./books";

const sample: Book = {
  id: 1,
  title: "潮汐观测手记",
  author: "沈砚舟",
  isbn: "978-7-0010-1001-1",
  category: "科普",
  createdAt: "2025-09-12T08:00:00Z",
};

describe("bookMatches", () => {
  it("matches category and empty keyword", () => {
    expect(bookMatches(sample, {})).toBe(true);
    expect(bookMatches(sample, { category: "科普" })).toBe(true);
    expect(bookMatches(sample, { category: "文学" })).toBe(false);
  });

  it("matches keyword against title, author and isbn", () => {
    expect(bookMatches(sample, { q: "潮汐" })).toBe(true);
    expect(bookMatches(sample, { q: "沈砚舟" })).toBe(true);
    expect(bookMatches(sample, { q: "1001" })).toBe(true);
    expect(bookMatches(sample, { q: "不存在" })).toBe(false);
  });
});

describe("buildBooksQuery", () => {
  it("returns an empty string without filters", () => {
    expect(buildBooksQuery({})).toBe("");
  });

  it("serializes category, keyword and paging", () => {
    expect(buildBooksQuery({ category: "科普", q: " 潮汐 ", page: 2, pageSize: 50 })).toBe(
      "?category=%E7%A7%91%E6%99%AE&q=%E6%BD%AE%E6%B1%90&page=2&pageSize=50",
    );
  });
});
