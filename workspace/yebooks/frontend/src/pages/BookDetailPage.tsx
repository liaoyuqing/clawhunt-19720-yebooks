import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { request } from "../api";
import type { Book } from "../lib/books";
import { formatDateTime } from "../lib/format";
import { PRINTING_STATUS_LABELS, type Printing } from "../lib/printings";

export default function BookDetailPage() {
  const { bookId } = useParams();
  const [book, setBook] = useState<Book | null>(null);
  const [printings, setPrintings] = useState<Printing[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setError("");
    Promise.all([
      request<Book>(`/api/books/${bookId}`),
      request<{ items: Printing[]; total: number }>(`/api/printings?bookId=${bookId}`),
    ])
      .then(([bookData, printingData]) => {
        if (cancelled) return;
        setBook(bookData);
        setPrintings(printingData.items);
      })
      .catch(() => {
        if (!cancelled) setError("书目详情加载失败");
      });
    return () => {
      cancelled = true;
    };
  }, [bookId]);

  if (error) return <p className="error">{error}</p>;
  if (!book) return <div className="page-loading">正在加载…</div>;

  return (
    <section className="panel">
      <div className="breadcrumb">
        <Link to="/books">书目</Link> / {book.title}
      </div>
      <h1 data-testid="book-title">{book.title}</h1>
      <dl className="meta-grid">
        <div><dt>作者</dt><dd>{book.author}</dd></div>
        <div><dt>ISBN</dt><dd>{book.isbn}</dd></div>
        <div><dt>类别</dt><dd>{book.category}</dd></div>
        <div><dt>入库时间</dt><dd>{formatDateTime(book.createdAt)}</dd></div>
      </dl>
      <h2>印次</h2>
      <table className="data-table" data-testid="printings-table">
        <thead>
          <tr>
            <th>印次</th>
            <th>页数</th>
            <th>开本</th>
            <th>纸张</th>
            <th>状态</th>
            <th>锁定时间</th>
          </tr>
        </thead>
        <tbody>
          {printings.map((printing) => (
            <tr key={printing.id} data-testid={`printing-row-${printing.id}`}>
              <td>第 {printing.printingNo} 次</td>
              <td>{printing.pages}</td>
              <td>{printing.trimSize}</td>
              <td>{printing.paper}</td>
              <td>{PRINTING_STATUS_LABELS[printing.status] ?? printing.status}</td>
              <td>{formatDateTime(printing.lockedAt)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
