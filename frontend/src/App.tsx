import React, { useEffect } from 'react'
import { useConveyorStore } from './store/conveyorStore'
import ControlPanel from './components/ControlPanel/ControlPanel'
import SideView from './components/SideView/SideView'
import TopView from './components/TopView/TopView'
import View3D from './components/View3D/View3D'
import DataTable from './components/DataTable/DataTable'
import StatsBar from './components/StatsBar/StatsBar'
import './styles/global.css'

// Voith Inertial Blue logo (light-on-dark, used on the dark header)
// @ts-ignore — SVG import via Vite
import voithLogo from '@logo/Voith_Logo_White_rgb.svg'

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
        <img
          src={voithLogo}
          alt="Voith"
          className="app-header__logo"
          onError={(e) => {
            ;(e.target as HTMLImageElement).style.display = 'none'
          }}
        />
        <div className="app-header__divider" />
        <span className="app-header__title">Conveyor Layout Editor</span>
        <div style={{ flex: 1 }} />
        <StatsBar />
      </header>

      {/* Control Panel */}
      <ControlPanel />

      {/* Main workspace */}
      <div className="workspace">
        {/* Full-width scrollable 2D canvas area */}
        <div className="canvas-scroll-area">
          <div className="canvas-stack">
            <div className="canvas-panel canvas-panel--stacked">
              <SideView />
            </div>
            <div className="canvas-panel canvas-panel--stacked">
              <TopView />
            </div>
          </div>
        </div>

        {/* Bottom row: 3D and Data Table side-by-side */}
        <div className="workspace-bottom-row">
          <div className="canvas-panel canvas-panel--lower">
            {layout && <View3D />}
          </div>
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
