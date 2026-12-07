
import { createFileRoute } from "@tanstack/react-router"
import { DataTablePreview } from "../components/dashboard/data-table-preview"

export const Route = createFileRoute("/")({
  component: OverviewPage,
})

function OverviewPage() {
  return (
    <div className="space-y-6 p-6">
      <div>
        <h1>Overview</h1>
        <p className="text-muted-foreground">
          Dashboard component preview
        </p>
      </div>

      <DataTablePreview />
    </div>
  )
}
