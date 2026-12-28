export interface Book {
  id: number;
  title: string;
  author: string;
  isbn: string;
  category: string;
  createdAt: string;
}

export interface BookFilters {
  category?: string;
  q?: string;
}

export function bookMatches(book: Book, filters: BookFilters): boolean {
  if (filters.category && book.category !== filters.category) return false;
  const keyword = (filters.q ?? "").trim().toLowerCase();
  if (!keyword) return true;
  return [book.title, book.author, book.isbn].some((value) => value.toLowerCase().includes(keyword));
}

export function buildBooksQuery(filters: BookFilters & { page?: number; pageSize?: number }): string {
  const params = new URLSearchParams();
  if (filters.category) params.set("category", filters.category);
  if (filters.q && filters.q.trim()) params.set("q", filters.q.trim());
  if (filters.page) params.set("page", String(filters.page));
  if (filters.pageSize) params.set("pageSize", String(filters.pageSize));
  const query = params.toString();
  return query ? `?${query}` : "";
}
