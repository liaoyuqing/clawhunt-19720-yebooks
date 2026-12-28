import { useEffect, useState } from "react";

import { request } from "../api";
import { formatDateTime } from "../lib/format";
import { PRINTING_STATUS_LABELS, type Printing } from "../lib/printings";

export default function PrintingsPage() {
  const [items, setItems] = useState<Printing[]>([]);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setError("");
    const query = status ? `?status=${status}` : "";
    request<{ items: Printing[]; total: number }>(`/api/printings${query}`)
      .then((data) => {
        if (!cancelled) setItems(data.items);
      })
      .catch(() => {
        if (!cancelled) setError("印次加载失败");
      });
    return () => {
      cancelled = true;
    };
  }, [status]);

  return (
    <section className="panel">
      <div className="panel-head">
        <h1>印次</h1>
      </div>
      <div className="filters">
        <label>
          状态
          <select data-testid="printings-filter-status" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">全部状态</option>
            <option value="draft">草稿</option>
            <option value="locked">已锁定</option>
          </select>
        </label>
        <span className="muted" data-testid="printings-total">共 {items.length} 条</span>
      </div>
      {error ? <p className="error">{error}</p> : null}
      <table className="data-table" data-testid="printings-table">
        <thead>
          <tr>
            <th>书目</th>
            <th>印次</th>
            <th>页数</th>
            <th>开本</th>
            <th>纸张</th>
            <th>状态</th>
            <th>创建时间</th>
          </tr>
        </thead>
        <tbody>
          {items.map((printing) => (
            <tr key={printing.id} data-testid={`printing-row-${printing.id}`}>
              <td>书目 #{printing.bookId}</td>
              <td>第 {printing.printingNo} 次</td>
              <td>{printing.pages}</td>
              <td>{printing.trimSize}</td>
              <td>{printing.paper}</td>
              <td>{PRINTING_STATUS_LABELS[printing.status] ?? printing.status}</td>
              <td>{formatDateTime(printing.createdAt)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
