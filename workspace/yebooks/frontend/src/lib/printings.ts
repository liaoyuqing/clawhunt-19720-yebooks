export interface Printing {
  id: number;
  bookId: number;
  printingNo: number;
  pages: number;
  trimSize: string;
  paper: string;
  status: string;
  lockedAt: string | null;
  createdAt: string;
}

export const PRINTING_STATUS_LABELS: Record<string, string> = {
  draft: "草稿",
  locked: "已锁定",
};
