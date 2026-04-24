import React, { useCallback, useMemo, useState } from 'react'
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from '@tanstack/react-table'
import { useConveyorStore } from '../../store/conveyorStore'
import type { ConveyorNode } from '../../types'

const helper = createColumnHelper<ConveyorNode>()

function EditableCell({
  value,
  nodeId,
  field,
}: {
  value: string | number
  nodeId: number
  field: keyof Pick<ConveyorNode, 'x' | 'y' | 'z' | 'tags'>
}) {
  const patchNode = useConveyorStore((s) => s.patchNode)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(String(value))

  const commit = useCallback(() => {
    setEditing(false)
    if (field === 'tags') {
      const tags = draft
        .split(';')
        .map((t) => t.trim())
        .filter(Boolean)
      patchNode(nodeId, { tags })
    } else {
      const num = parseFloat(draft)
      if (!isNaN(num)) patchNode(nodeId, { [field]: num })
    }
  }, [draft, field, nodeId, patchNode])

  if (!editing) {
    return (
      <span
        className="table-cell-value"
        onClick={() => {
          setDraft(String(value))
          setEditing(true)
        }}
        title="Click to edit"
      >
        {String(value)}
      </span>
    )
  }

  return (
    <input
      className="table-cell-input"
      value={draft}
      autoFocus
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === 'Enter') commit()
        if (e.key === 'Escape') setEditing(false)
      }}
    />
  )
}

export default function DataTable() {
  const layout = useConveyorStore((s) => s.layout)
  const selectedNodeId = useConveyorStore((s) => s.selectedNodeId)
  const selectNode = useConveyorStore((s) => s.selectNode)

  const nodes = layout?.nodes ?? []

  const columns = useMemo(
    () => [
      helper.accessor('id', {
        header: 'ID',
        cell: (info) => <span className="table-cell-id">{info.getValue()}</span>,
        size: 48,
      }),
      helper.accessor('strand', {
        header: 'Strand',
        cell: (info) => (
          <span className={`strand-badge strand-${info.getValue()}`}>
            {info.getValue() === 0 ? 'Carry' : 'Return'}
          </span>
        ),
        size: 72,
      }),
      helper.accessor('x', {
        header: 'X (m)',
        cell: (info) => (
          <EditableCell
            value={info.getValue().toFixed(2)}
            nodeId={info.row.original.id}
            field="x"
          />
        ),
      }),
      helper.accessor('y', {
        header: 'Y (m)',
        cell: (info) => (
          <EditableCell
            value={info.getValue().toFixed(2)}
            nodeId={info.row.original.id}
            field="y"
          />
        ),
      }),
      helper.accessor('z', {
        header: 'Z (m)',
        cell: (info) => (
          <EditableCell
            value={info.getValue().toFixed(2)}
            nodeId={info.row.original.id}
            field="z"
          />
        ),
      }),
      helper.accessor('tags', {
        header: 'Tags',
        cell: (info) => (
          <EditableCell
            value={info.getValue().join('; ')}
            nodeId={info.row.original.id}
            field="tags"
          />
        ),
      }),
    ],
    [],
  )

  const table = useReactTable({
    data: nodes,
    columns,
    getCoreRowModel: getCoreRowModel(),
  })

  return (
    <div className="data-table-wrapper">
      <table className="data-table">
        <thead>
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((h) => (
                <th key={h.id} style={{ width: h.getSize() !== 150 ? h.getSize() : undefined }}>
                  {flexRender(h.column.columnDef.header, h.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => {
            const isSelected = row.original.id === selectedNodeId
            return (
              <tr
                key={row.id}
                className={isSelected ? 'row-selected' : ''}
                onClick={() => selectNode(row.original.id === selectedNodeId ? null : row.original.id)}
              >
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>
                ))}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
