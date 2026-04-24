import React, { useCallback, useMemo, useRef, useState } from 'react'
import { Stage, Layer, Group, Line, Circle, Rect, Text } from 'react-konva'
import type { KonvaEventObject } from 'konva/lib/Node'
import type Konva from 'konva'
import { useConveyorStore } from '../../store/conveyorStore'
import { buildViewport, dataToCanvas, canvasToData } from '../canvas/viewport'
import { findSnap } from '../../hooks/useSnapping'
import { useResizeObserver } from '../../hooks/useResizeObserver'
import { getTaggedLoopConnectors } from '../pathConnections'

// Colours matching config.toml
const C_CARRY = '#021B80'
const C_RETURN = '#d62728'
const C_SELECTED = '#ff7f0e'
const MARKER_R = 6
const MIN_SCALE = 0.5
const MAX_SCALE = 6
const MIN_Z_VIEW_SCALE = 0.05
const MAX_Z_VIEW_SCALE = 2

type ViewTransform = {
  scale: number
  x: number
  y: number
}

function toWorldPointer(pos: { x: number; y: number }, t: ViewTransform) {
  return {
    x: (pos.x - t.x) / t.scale,
    y: (pos.y - t.y) / t.scale,
  }
}

export default function SideView() {
  const layout = useConveyorStore((s) => s.layout)
  const selectedNodeId = useConveyorStore((s) => s.selectedNodeId)
  const editMode = useConveyorStore((s) => s.editMode)
  const snapState = useConveyorStore((s) => s.snapState)
  const selectNode = useConveyorStore((s) => s.selectNode)
  const setSnapState = useConveyorStore((s) => s.setSnapState)
  const patchNode = useConveyorStore((s) => s.patchNode)
  const addNode = useConveyorStore((s) => s.addNode)
  const setEditMode = useConveyorStore((s) => s.setEditMode)

  const [containerRef, size] = useResizeObserver<HTMLDivElement>()
  const { width, height } = size
  const stageRef = useRef<Konva.Stage | null>(null)
  const panRef = useRef<{ active: boolean; x: number; y: number }>({ active: false, x: 0, y: 0 })
  const [view, setView] = useState<ViewTransform>({ scale: 1, x: 0, y: 0 })
  const [zViewScale, setZViewScale] = useState(0.5)

  // Map node index → [s, z] from the profile
  const profile = layout?.unwrapped_profile ?? []
  const nodes = layout?.nodes ?? []

  const carryNodes = nodes.filter((n) => n.strand === 0)
  const returnNodes = nodes.filter((n) => n.strand === 1)
  const connectors = useMemo(() => getTaggedLoopConnectors(nodes), [nodes])

  // Build arrays of (s, z) for each node via profile[node.id]
  const nodeS = nodes.map((n) => profile[n.id]?.[0] ?? 0)
  const nodeZ = nodes.map((n) => profile[n.id]?.[1] ?? n.z)

  // Vertical exaggeration: stretch Z axis so carry/return separation is visible.
  // Real conveyors have small Z ranges relative to belt length — this makes the
  // profile readable without affecting stored data.
  const Z_SCALE = 20
  // Smaller value => smaller visible Z range => more apparent distance between strands.
  // This is now dynamic and changes while scrolling.
  const Z_VIEW_SCALE = zViewScale

  const nodeZScaled = nodeZ.map((z) => z * Z_SCALE)

  // Mirror return-strand S values so both carry and return span the same
  // x-range [0, totalS]. Carry: left→right (tail→head).
  // Return: right→left (head→tail), mirrored to same horizontal range.
  const totalS = nodeS.length > 0 ? Math.max(...nodeS, 1) : 1
  const plotS = nodes.map((n) => n.strand === 0 ? nodeS[n.id] : totalS - nodeS[n.id])

  const vp = useMemo(() => {
    if (!width || !height) return null
    const base = buildViewport(plotS, nodeZScaled, width, height, 45)
    const yCenter = (base.yMin + base.yMax) / 2
    const yHalfSpan = Math.max(((base.yMax - base.yMin) * Z_VIEW_SCALE) / 2, 1e-6)
    return {
      ...base,
      yMin: yCenter - yHalfSpan,
      yMax: yCenter + yHalfSpan,
    }
  }, [plotS.join(','), nodeZScaled.join(','), width, height, Z_VIEW_SCALE])

  const handleMouseMove = useCallback(
    (e: KonvaEventObject<MouseEvent>) => {
      if (!vp) return
      if (panRef.current.active) {
        const pos = e.target.getStage()!.getPointerPosition()
        if (!pos) return
        const dx = pos.x - panRef.current.x
        const dy = pos.y - panRef.current.y
        panRef.current = { active: true, x: pos.x, y: pos.y }
        setView((prev) => ({ ...prev, x: prev.x + dx, y: prev.y + dy }))
        return
      }
      const pos = e.target.getStage()!.getPointerPosition()!
      const world = toWorldPointer(pos, view)
      const [dataX, dataY] = canvasToData(vp, world.x, world.y)
      const snap = findSnap({
        cursorDataX: dataX,
        cursorDataY: dataY,
        nodes,
        nodeXs: plotS,
        nodeYs: nodeZScaled,
        xRange: [vp.xMin, vp.xMax],
        yRange: [vp.yMin, vp.yMax],
      })
      setSnapState(snap)
    },
    [vp, nodes, plotS, nodeZScaled, setSnapState, view],
  )

  const handleMouseLeave = useCallback(() => {
    panRef.current.active = false
    setSnapState(null)
  }, [setSnapState])

  const handleWheel = useCallback(
    (e: KonvaEventObject<WheelEvent>) => {
      e.evt.preventDefault()
      const pos = e.target.getStage()?.getPointerPosition()
      if (!pos) return

      setZViewScale((prev) => {
        const next = prev * (e.evt.deltaY > 0 ? 1.1 : 0.9)
        return Math.min(MAX_Z_VIEW_SCALE, Math.max(MIN_Z_VIEW_SCALE, next))
      })

      setView((prev) => {
        const world = toWorldPointer(pos, prev)
        const nextScale = Math.max(
          MIN_SCALE,
          Math.min(MAX_SCALE, prev.scale * (e.evt.deltaY > 0 ? 0.9 : 1.1)),
        )
        return {
          scale: nextScale,
          x: pos.x - world.x * nextScale,
          y: pos.y - world.y * nextScale,
        }
      })
    },
    [],
  )

  const handleMouseUp = useCallback(() => {
    panRef.current.active = false
  }, [])

  const handleStagePointerDown = useCallback(
    (e: KonvaEventObject<MouseEvent>) => {
      if (!vp) return
      if (e.evt.button === 1 || e.evt.button === 2) {
        const pos = e.target.getStage()!.getPointerPosition()
        if (pos) {
          panRef.current = { active: true, x: pos.x, y: pos.y }
        }
        return
      }
      // Only handle background clicks (not node circles)
      if (e.target !== e.target.getStage() && e.target.name() !== 'bg') return

      const pos = e.target.getStage()!.getPointerPosition()!
      const world = toWorldPointer(pos, view)
      const [_dataX, dataZScaled] = canvasToData(vp, world.x, world.y)

      if (editMode === 'add-node') {
        const z = snapState ? snapState.y / Z_SCALE : dataZScaled / Z_SCALE
        if (selectedNodeId !== null) {
          const n = nodes.find((x) => x.id === selectedNodeId)
          if (n) addNode(n.x, n.y, z)
        }
        return
      }

      // Move selected node's Z
      if (selectedNodeId !== null && e.target.name() === 'bg') {
        const finalZ = snapState ? snapState.y / Z_SCALE : dataZScaled / Z_SCALE
        patchNode(selectedNodeId, { z: finalZ })
        selectNode(null)
      }
    },
    [vp, editMode, selectedNodeId, snapState, nodes, addNode, patchNode, selectNode, view],
  )

  const handleNodeDragEnd = useCallback(
    (nodeId: number, e: KonvaEventObject<DragEvent>) => {
      if (!vp) return
      const pos = { x: e.target.x(), y: e.target.y() }
      const [, dataZScaled] = canvasToData(vp, pos.x, pos.y)
      patchNode(nodeId, { z: dataZScaled / Z_SCALE })
    },
    [vp, patchNode],
  )

  if (!layout || !vp || !width || !height) {
    return <div ref={containerRef} className="canvas-container" style={{ flex: 1 }} />
  }

  // Build polyline flat arrays for Konva Line
  const carryPoints = carryNodes.flatMap((n) => dataToCanvas(vp, plotS[n.id] ?? 0, nodeZScaled[n.id] ?? n.z * Z_SCALE))
  const returnPoints = returnNodes.flatMap((n) => dataToCanvas(vp, plotS[n.id] ?? 0, nodeZScaled[n.id] ?? n.z * Z_SCALE))

  return (
    <div ref={containerRef} className="canvas-container" style={{ flex: 1, position: 'relative' }}>
      <Stage
        ref={stageRef}
        width={width}
        height={height}
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        onMouseDown={handleStagePointerDown}
        onMouseUp={handleMouseUp}
        onWheel={handleWheel}
        onContextMenu={(e) => e.evt.preventDefault()}
        style={{ cursor: panRef.current.active ? 'grabbing' : editMode === 'add-node' ? 'crosshair' : 'default' }}
      >
        <Layer>
          <Group x={view.x} y={view.y} scaleX={view.scale} scaleY={view.scale}>
            {/* Background hit target */}
            <Rect name="bg" x={0} y={0} width={width} height={height} fill="transparent" />

            {/* Axis labels */}
            <Text x={vp.pad} y={height - 18} text="Cumulative arc length (m)" fontSize={11} fill="#5C635E" />
            <Text x={4} y={vp.pad} text="Z (m)" fontSize={11} fill="#5C635E" rotation={-90} offsetY={-4} />

            {/* Carry path */}
            {carryPoints.length >= 4 && (
              <Line points={carryPoints} stroke={C_CARRY} strokeWidth={2} lineCap="round" lineJoin="round" />
            )}

            {/* Return path */}
            {returnPoints.length >= 4 && (
              <Line points={returnPoints} stroke={C_RETURN} strokeWidth={2} dash={[8, 4]} lineCap="round" />
            )}

            {connectors.map((c, idx) => {
              const source = nodes.find((n) => n.id === c.sourceId)
              const target = nodes.find((n) => n.id === c.targetId)
              if (!source || !target) return null

              const [sx, sy] = dataToCanvas(
                vp,
                plotS[source.id] ?? 0,
                nodeZScaled[source.id] ?? source.z * Z_SCALE,
              )
              const [tx, ty] = dataToCanvas(
                vp,
                plotS[target.id] ?? 0,
                nodeZScaled[target.id] ?? target.z * Z_SCALE,
              )

              return (
                <Line
                  key={`connector-${idx}`}
                  points={[sx, sy, tx, ty]}
                  stroke="#5A5F66"
                  strokeWidth={1.5}
                  lineCap="round"
                />
              )
            })}

            {/* Node markers */}
            {nodes.map((n) => {
              const [cx, cy] = dataToCanvas(vp, plotS[n.id] ?? 0, nodeZScaled[n.id] ?? n.z * Z_SCALE)
              const isSelected = n.id === selectedNodeId
              const color = isSelected ? C_SELECTED : n.strand === 0 ? C_CARRY : C_RETURN
              return (
                <Circle
                  key={n.id}
                  x={cx}
                  y={cy}
                  radius={isSelected ? MARKER_R + 3 : MARKER_R}
                  fill={color}
                  stroke="white"
                  strokeWidth={1.5}
                  draggable={editMode !== 'add-node'}
                  onDragStart={() => selectNode(n.id)}
                  onDragEnd={(e) => handleNodeDragEnd(n.id, e)}
                  onMouseDown={(e) => {
                    e.cancelBubble = true
                    selectNode(n.id)
                  }}
                  onMouseEnter={(e) => {
                    const stage = e.target.getStage()!
                    stage.container().style.cursor = 'grab'
                  }}
                  onMouseLeave={(e) => {
                    const stage = e.target.getStage()!
                    stage.container().style.cursor = editMode === 'add-node' ? 'crosshair' : 'default'
                  }}
                />
              )
            })}
          </Group>
        </Layer>
      </Stage>
      <div className="view-label">Side View (Stretched)</div>
    </div>
  )
}
