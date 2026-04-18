import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationLink,
  PaginationEllipsis
} from '@/components/ui/pagination';

export function TablePagination({ pagination, setPage }) {
  const { currentPage, totalPages, totalItems, rowsPerPage } = pagination;

  const start = (currentPage - 1) * rowsPerPage + 1;
  const end = Math.min(currentPage * rowsPerPage, totalItems);

  const pages = [];
  const maxPages = 5;

  if (totalPages <= maxPages) {
    for (let i = 1; i <= totalPages; i++) pages.push(i);
  } else {
    pages.push(1);
    if (currentPage > 3) pages.push('...');
    const s = Math.max(2, currentPage - 1);
    const e = Math.min(totalPages - 1, currentPage + 1);

    for (let i = s; i <= e; i++) pages.push(i);
    if (currentPage < totalPages - 2) pages.push('...');
    pages.push(totalPages);
  }

  const baseBtn =
    'px-3 py-1.5 rounded-full border border-zinc-300 bg-white text-sm transition-all ' +
    'hover:bg-zinc-100 hover:shadow-sm active:scale-95 cursor-pointer';

  const activeBtn =
    'px-3 py-1.5 rounded-full bg-zinc-900 text-white text-sm shadow-md ' +
    'hover:bg-zinc-900 hover:shadow-lg transition-all cursor-pointer';

  const disabledBtn =
    'px-3 py-1.5 rounded-full border border-zinc-200 bg-zinc-100 text-zinc-400 ' +
    'opacity-40 cursor-not-allowed pointer-events-none';

  return (
    <div className="flex flex-col sm:flex-row justify-between items-center py-3 px-4 gap-3">
      {/* RECORD INFO */}
      <div className="text-sm text-zinc-500">
        {start}–{end} of {totalItems} records
      </div>

      <Pagination>
        <PaginationContent className="flex items-center gap-2">
          {/* PREVIOUS BUTTON */}
          <PaginationItem>
            <button
              className={currentPage === 1 ? disabledBtn : baseBtn}
              onClick={() => currentPage > 1 && setPage(currentPage - 1)}>
              ← Prev
            </button>
          </PaginationItem>

          {/* PAGE NUMBERS */}
          {pages.map((p, i) =>
            p === '...' ? (
              <PaginationItem key={i}>
                <PaginationEllipsis className="text-zinc-500" />
              </PaginationItem>
            ) : (
              <PaginationItem key={i}>
                <button
                  onClick={() => setPage(p)}
                  className={p === currentPage ? activeBtn : baseBtn}>
                  {p}
                </button>
              </PaginationItem>
            )
          )}

          {/* NEXT BUTTON */}
          <PaginationItem>
            <button
              className={currentPage === totalPages ? disabledBtn : baseBtn}
              onClick={() => currentPage < totalPages && setPage(currentPage + 1)}>
              Next →
            </button>
          </PaginationItem>
        </PaginationContent>
      </Pagination>
    </div>
  );
}
