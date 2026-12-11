
import type { KeyboardEvent, ReactNode } from "react"
import { cn } from "cn"

type RowTone = "warning" | "loss" | "gain"

type DataTableColumn<T> = {
  key: keyof T
  header: ReactNode
  cell: (row: T) => ReactNode
  align?: "left" | "center" | "right"
}

type DataTableProps<T> = {
  rows: T[]
  getRowId: (row: T) => string | number
  columns: DataTableColumn<T>[]
  rowTone?: (row: T) => RowTone | undefined
  selectedId?: string | number
  onRowClick?: (row: T) => void
  footer?: ReactNode
}

const toneClasses: Record<RowTone, string> = {
  warning: "bg-warning-muted",
  loss: "bg-loss-muted",
  gain: "bg-gain-muted",
}

export function DataTable<T extends object>({
  rows,
  getRowId,
  columns,
  rowTone,
  selectedId,
  onRowClick,
  footer,
}: DataTableProps<T>) {
  function handleKeyDown(
    event: KeyboardEvent<HTMLTableRowElement>,
    row: T
  ) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault()
      onRowClick?.(row)
    }
  }

  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full border-collapse text-left text-xs">
        <thead className="bg-muted">
          <tr>
            {columns.map((column) => (
              <th
                key={String(column.key)}
                scope="col"
                className={cn(
                  "h-8 px-3 text-[9px] font-bold uppercase tracking-wide text-muted-foreground",
                  column.align === "right" && "text-right",
                  column.align === "center" && "text-center"
                )}
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {rows.map((row) => {
            const rowId = getRowId(row)
            const isSelected = rowId === selectedId
            const tone = rowTone?.(row)

            return (
              <tr
                key={rowId}
                aria-selected={isSelected}
                tabIndex={onRowClick ? 0 : undefined}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                onKeyDown={
                  onRowClick
                    ? (event) => handleKeyDown(event, row)
                    : undefined
                }
                className={cn(
                  "h-9 border-b border-border transition-colors",
                  isSelected && "bg-selected",
                  !isSelected && tone && toneClasses[tone],
                  onRowClick &&
                    "cursor-pointer hover:bg-muted/70 focus-visible:outline-2 focus-visible:outline-ring"
                )}
              >
                {columns.map((column) => (
                  <td
                    key={String(column.key)}
                    className={cn(
                      "px-3 py-2 text-foreground",
                      column.align === "right" &&
                        "text-right tabular-nums",
                      column.align === "center" && "text-center"
                    )}
                  >
                    {column.cell(row)}
                  </td>
                ))}
              </tr>
            )
          })}
        </tbody>

        {footer && <tfoot>{footer}</tfoot>}
      </table>
    </div>
  )
}
