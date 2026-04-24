import React, { useRef } from 'react'
import { useConveyorStore } from '../../store/conveyorStore'
import { exportCSVUrl, exportJSONUrl } from '../../api'

const NODE_TAGS = ['pulley', 'motor', 'feed', 'discharge', 'takeup', 'tail', 'head']

export default function ControlPanel() {
  const editMode = useConveyorStore((s) => s.editMode)
  const selectedNodeId = useConveyorStore((s) => s.selectedNodeId)
  const isLoading = useConveyorStore((s) => s.isLoading)
  const error = useConveyorStore((s) => s.error)
  const addNodeStrand = useConveyorStore((s) => s.addNodeStrand)
  const addNodeTag = useConveyorStore((s) => s.addNodeTag)
  const setEditMode = useConveyorStore((s) => s.setEditMode)
  const setAddNodeConfig = useConveyorStore((s) => s.setAddNodeConfig)
  const uploadCSV = useConveyorStore((s) => s.uploadCSV)
  const deleteNode = useConveyorStore((s) => s.deleteNode)

  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      uploadCSV(file)
      // Reset so same file can be re-uploaded
      e.target.value = ''
    }
  }

  const toggleAddMode = () => {
    setEditMode(editMode === 'add-node' ? 'idle' : 'add-node')
  }

  const handleDelete = () => {
    if (selectedNodeId !== null) deleteNode(selectedNodeId)
  }

  const handleExportCSV = () => {
    const a = document.createElement('a')
    a.href = exportCSVUrl()
    a.download = 'conveyor_layout.csv'
    a.click()
  }

  const handleExportJSON = () => {
    const a = document.createElement('a')
    a.href = exportJSONUrl()
    a.download = 'conveyor_layout.json'
    a.click()
  }

  return (
    <div className="control-panel">
      <div className="control-panel__actions">
        {/* Upload */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />
        <button
          className="btn btn--secondary"
          onClick={() => fileInputRef.current?.click()}
          disabled={isLoading}
          title="Load a CSV file"
        >
          {isLoading ? 'Loading…' : 'Upload CSV'}
        </button>

        {/* Add Node toggle */}
        <button
          className={`btn ${editMode === 'add-node' ? 'btn--active' : 'btn--primary'}`}
          onClick={toggleAddMode}
          title="Click the Top View canvas to place a new node"
        >
          {editMode === 'add-node' ? '✕ Cancel' : '+ Add Node'}
        </button>

        {/* Strand & tag selection for new nodes */}
        <select
          className="select--inline"
          value={addNodeStrand}
          onChange={(e) => setAddNodeConfig(parseInt(e.target.value), addNodeTag)}
          title="Strand for new node"
        >
          <option value={0}>Carry</option>
          <option value={1}>Return</option>
        </select>
        <select
          className="select--inline"
          value={addNodeTag}
          onChange={(e) => setAddNodeConfig(addNodeStrand, e.target.value)}
          title="Tag for new node"
        >
          <option value="">— tag —</option>
          {NODE_TAGS.map((t) => (
            <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
          ))}
        </select>

        {/* Delete selected */}
        <button
          className="btn btn--danger"
          onClick={handleDelete}
          disabled={selectedNodeId === null}
          title={selectedNodeId !== null ? `Delete node ${selectedNodeId}` : 'Select a node first'}
        >
          Delete Node
        </button>

        {/* Export */}
        <button className="btn btn--secondary" onClick={handleExportCSV} title="Download as CSV">
          Export CSV
        </button>
        <button className="btn btn--secondary" onClick={handleExportJSON} title="Download as JSON">
          Export JSON
        </button>
      </div>

      <div className="control-panel__status">
        {editMode === 'add-node' && (
          <span className="mode-badge mode-badge--add">
            ● Add Node Mode — click Top View to place
          </span>
        )}
        {editMode === 'idle' && selectedNodeId !== null && (
          <span className="mode-badge mode-badge--selected">
            Node {selectedNodeId} selected — drag to move, or click canvas to relocate
          </span>
        )}
        {editMode === 'idle' && selectedNodeId === null && (
          <span className="mode-badge mode-badge--idle">Idle — click a node to select</span>
        )}
        {error && <span className="mode-badge mode-badge--error">⚠ {error}</span>}
      </div>
    </div>
  )
}
