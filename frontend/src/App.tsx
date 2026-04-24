import React, { useEffect } from 'react'
import { useConveyorStore } from './store/conveyorStore'
import ControlPanel from './components/ControlPanel/ControlPanel'
import SideView from './components/SideView/SideView'
import TopView from './components/TopView/TopView'
import View3D from './components/View3D/View3D'
import DataTable from './components/DataTable/DataTable'
import StatsBar from './components/StatsBar/StatsBar'
import './styles/global.css'


export default function App() {
  const loadLayout = useConveyorStore((s) => s.loadLayout)
  const isLoading = useConveyorStore((s) => s.isLoading)
  const layout = useConveyorStore((s) => s.layout)

  useEffect(() => {
    loadLayout()
  }, [loadLayout])

  return (
    <div className="app-shell">
      {/* Header */}
      <header className="app-header">
        <span className="app-header__title">Conveyor Layout Editor</span>
        <div style={{ flex: 1 }} />
        <StatsBar />
      </header>

      {/* Control Panel */}
      <ControlPanel />

      {/* Main workspace */}
      <div className="workspace">
        {/* Full-height layout: canvases on left, table on right */}
        <div className="workspace-main">
          {/* Left side: stacked canvases (3D, Side, Top) */}
          <div className="canvas-scroll-area">
            <div className="canvas-stack">
              <div className="canvas-panel canvas-panel--stacked">
                {layout && <View3D />}
              </div>
              <div className="canvas-panel canvas-panel--stacked">
                <SideView />
              </div>
              <div className="canvas-panel canvas-panel--stacked">
                <TopView />
              </div>
            </div>
          </div>

          {/* Right side: Data table */}
          <div className="table-panel">
            <DataTable />
          </div>
        </div>
      </div>

      {/* Loading overlay */}
      {isLoading && (
        <div className="loading-overlay">Loading layout…</div>
      )}
    </div>
  )
}
