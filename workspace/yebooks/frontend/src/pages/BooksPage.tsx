import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { request } from "../api";
import { buildBooksQuery, type Book } from "../lib/books";
import { formatDateTime } from "../lib/format";

interface BookListResponse {
  items: Book[];
  total: number;
  page: number;
  pageSize: number;
}

interface CategoryItem {
  id: number;
  name: string;
}

export default function BooksPage() {
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [items, setItems] = useState<Book[]>([]);
  const [total, setTotal] = useState(0);
  const [category, setCategory] = useState("");
  const [keyword, setKeyword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    request<{ items: CategoryItem[] }>("/api/categories")
      .then((data) => setCategories(data.items))
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    request<BookListResponse>(
      "/api/books" + buildBooksQuery({ category: category || undefined, q: keyword || undefined, pageSize: 50 }),
    )
      .then((data) => {
        if (cancelled) return;
        setItems(data.items);
        setTotal(data.total);
      })
      .catch(() => {
        if (!cancelled) setError("书目加载失败");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [category, keyword]);

  const exportHref = "/api/exports/books.csv" + buildBooksQuery({ category: category || undefined });

  return (
    <section className="panel">
      <div className="panel-head">
        <h1>书目</h1>
        <a className="button secondary" data-testid="books-export" href={exportHref} target="_blank" rel="noreferrer">
          导出 CSV
        </a>
      </div>
      <div className="filters">
        <label>
          类别
          <select data-testid="books-filter-category" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">全部类别</option>
            {categories.map((item) => (
              <option key={item.id} value={item.name}>{item.name}</option>
            ))}
          </select>
        </label>
        <label>
          搜索
          <input
            data-testid="books-search"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
          />
        </label>
        <span className="muted" data-testid="books-total">共 {total} 本</span>
      </div>
      {error ? <p className="error">{error}</p> : null}
      <table className="data-table" data-testid="books-table">
        <thead>
          <tr>
            <th>书名</th>
            <th>作者</th>
            <th>ISBN</th>
            <th>类别</th>
            <th>入库时间</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {items.map((book) => (
            <tr key={book.id} data-testid={`book-row-${book.id}`}>
              <td>{book.title}</td>
              <td>{book.author}</td>
              <td>{book.isbn}</td>
              <td>{book.category}</td>
              <td>{formatDateTime(book.createdAt)}</td>
              <td>
                <Link to={`/books/${book.id}`}>查看</Link>
              </td>
            </tr>
          ))}
          {!loading && items.length === 0 ? (
            <tr>
              <td colSpan={6} className="muted">没有符合条件的书目</td>
            </tr>
          ) : null}
        </tbody>
      </table>
    </section>
  );
}
