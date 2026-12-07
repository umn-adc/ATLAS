import { useState } from "react"
import { DataTable } from "../ui/data-table"
import { Panel } from "../ui/panel"
type Deployment = {
  id: string
  name: string
  strategy: string
  status: string
  capital: string
  pnl: string
}

type Position = {
  id: string
  symbol: string
  side: string
  quantity: number
  entryPrice: string
  markPrice: string
  unrealizedPnl: string
}

const deployments: Deployment[] = [
  {
    id: "1",
    name: "Momentum Alpha",
    strategy: "Trend Following",
    status: "Live",
    capital: "$125,000",
    pnl: "+$2,450",
  },
  {
    id: "2",
    name: "Mean Reversion",
    strategy: "Mean Reversion",
    status: "Warning",
    capital: "$85,000",
    pnl: "-$320",
  },
  {
    id: "3",
    name: "Breakout Pro",
    strategy: "Breakout",
    status: "Live",
    capital: "$100,000",
    pnl: "+$1,820",
  },
]

const positions: Position[] = [
  {
    id: "1",
    symbol: "AAPL",
    side: "Long",
    quantity: 100,
    entryPrice: "$220.50",
    markPrice: "$228.75",
    unrealizedPnl: "+$825.00",
  },
  {
    id: "2",
    symbol: "TSLA",
    side: "Short",
    quantity: 50,
    entryPrice: "$345.00",
    markPrice: "$352.00",
    unrealizedPnl: "-$350.00",
  },
  {
    id: "3",
    symbol: "NVDA",
    side: "Long",
    quantity: 75,
    entryPrice: "$180.00",
    markPrice: "$192.00",
    unrealizedPnl: "+$900.00",
  },
]

export function DataTablePreview() {
  const [selectedDeployment, setSelectedDeployment] = useState<string>()
  const [selectedPosition, setSelectedPosition] = useState<string>()

  return (
    <div className="space-y-6">
      <Panel title="Live Deployments">
        <DataTable
          rows={deployments}
          getRowId={(row) => row.id}
          selectedId={selectedDeployment}
          onRowClick={(row) => setSelectedDeployment(row.id)}
          rowTone={(row) =>
            row.status === "Warning" ? "warning" : undefined
          }
          columns={[
            { key: "name", header: "Name", cell: (row) => row.name },
            { key: "strategy", header: "Strategy", cell: (row) => row.strategy },
            { key: "status", header: "Status", cell: (row) => row.status },
            { key: "capital", header: "Capital", align: "right", cell: (row) => row.capital },
            { key: "pnl", header: "P&L", align: "right", cell: (row) => row.pnl },
          ]}
        />
      </Panel>

      <Panel title="Open Positions">
        <DataTable
          rows={positions}
          getRowId={(row) => row.id}
          selectedId={selectedPosition}
          onRowClick={(row) => setSelectedPosition(row.id)}
          rowTone={(row) =>
            row.unrealizedPnl.startsWith("-") ? "loss" : "gain"
          }
          columns={[
            { key: "symbol", header: "Symbol", cell: (row) => row.symbol },
            { key: "side", header: "Side", cell: (row) => row.side },
            { key: "quantity", header: "Quantity", align: "right", cell: (row) => row.quantity },
            { key: "entryPrice", header: "Entry Price", align: "right", cell: (row) => row.entryPrice },
            { key: "markPrice", header: "Mark Price", align: "right", cell: (row) => row.markPrice },
            { key: "unrealizedPnl", header: "Unrealized P&L", align: "right", cell: (row) => row.unrealizedPnl },
          ]}
          footer={
            <tr className="border-t-2 border-border font-semibold">
              <td colSpan={5} className="px-3 py-3 text-right">
                Total Unrealized P&L
              </td>
              <td className="px-3 py-3 text-right tabular-nums">
                +$1,375.00
              </td>
            </tr>
          }
        />
      </Panel>
    </div>
  )
}
