import React, { useEffect, useState } from 'react'
import { fetchStats } from '../../api'
import type { LayoutStats } from '../../types'
import { useConveyorStore } from '../../store/conveyorStore'

function fmt(n: number, dec = 1): string {
  return n.toFixed(dec)
}

export default function StatsBar() {
  const layout = useConveyorStore((s) => s.layout)
  const [stats, setStats] = useState<LayoutStats | null>(null)

  useEffect(() => {
    if (!layout) return
    fetchStats()
      .then(setStats)
      .catch(() => {/* ignore stats errors */})
  }, [layout])

  if (!stats) return <div className="stats-bar" />

  return (
    <div className="stats-bar">
      <span className="stats-item">
        <span className="stats-label">Nodes</span>
        <span className="stats-value">{stats.total_nodes}</span>
      </span>
      <span className="stats-divider">·</span>
      <span className="stats-item">
        <span className="stats-label carry">Carry</span>
        <span className="stats-value">{stats.carry_nodes}</span>
      </span>
      <span className="stats-item">
        <span className="stats-label return">Return</span>
        <span className="stats-value">{stats.return_nodes}</span>
      </span>
      <span className="stats-divider">·</span>
      <span className="stats-item">
        <span className="stats-label">Belt Length</span>
        <span className="stats-value">{fmt(stats.total_length_m / 1000, 2)} km</span>
      </span>
      <span className="stats-divider">·</span>
      <span className="stats-item">
        <span className="stats-label">Elevation</span>
        <span className="stats-value">
          {fmt(stats.elevation_min_m)} → {fmt(stats.elevation_max_m)} m
        </span>
      </span>
    </div>
  )
}
