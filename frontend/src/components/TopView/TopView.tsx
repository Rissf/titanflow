import React, { useCallback, useMemo, useRef, useState } from 'react'
import { Stage, Layer, Group, Line, Circle, Rect, Text } from 'react-konva'
import type { KonvaEventObject } from 'konva/lib/Node'
import { useConveyorStore } from '../../store/conveyorStore'
import { buildViewport, dataToCanvas, canvasToData } from '../canvas/viewport'
import { findSnap } from '../../hooks/useSnapping'
import { useResizeObserver } from '../../hooks/useResizeObserver'
import { getTaggedLoopConnectors } from '../pathConnections'

const C_CARRY = '#021B80'
const C_RETURN = '#d62728'
const C_SELECTED = '#ff7f0e'
const MARKER_R = 6
const MIN_SCALE = 0.5
const MAX_SCALE = 6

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

export default function TopView() {
  const layout = useConveyorStore((s) => s.layout)
  const selectedNodeId = useConveyorStore((s) => s.selectedNodeId)
  const editMode = useConveyorStore((s) => s.editMode)
  const snapState = useConveyorStore((s) => s.snapState)
  const selectNode = useConveyorStore((s) => s.selectNode)
  const setSnapState = useConveyorStore((s) => s.setSnapState)
  const patchNode = useConveyorStore((s) => s.patchNode)
  const addNode = useConveyorStore((s) => s.addNode)

  const [containerRef, size] = useResizeObserver<HTMLDivElement>()
  const { width, height } = size
  const panRef = useRef<{ active: boolean; x: number; y: number }>({ active: false, x: 0, y: 0 })
  const [view, setView] = useState<ViewTransform>({ scale: 1, x: 0, y: 0 })

  const nodes = layout?.nodes ?? []
  const nodeXs = nodes.map((n) => n.x)
  const nodeYs = nodes.map((n) => n.y)

  const carryNodes = nodes.filter((n) => n.strand === 0)
  const returnNodes = nodes.filter((n) => n.strand === 1)
  const connectors = useMemo(() => getTaggedLoopConnectors(nodes), [nodes])

  const vp = useMemo(() => {
    if (!width || !height) return null
    return buildViewport(nodeXs, nodeYs, width, height, 45)
  }, [nodeXs.join(','), nodeYs.join(','), width, height])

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
        nodeXs,
        nodeYs,
        xRange: [vp.xMin, vp.xMax],
        yRange: [vp.yMin, vp.yMax],
      })
      setSnapState(snap)
    },
    [vp, nodes, nodeXs, nodeYs, setSnapState, view],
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
      if (e.target !== e.target.getStage() && e.target.name() !== 'bg') return

      const pos = e.target.getStage()!.getPointerPosition()!
      const world = toWorldPointer(pos, view)
      const [rawX, rawY] = canvasToData(vp, world.x, world.y)
      const finalX = snapState ? snapState.x : rawX
      const finalY = snapState ? snapState.y : rawY

      if (editMode === 'add-node') {
        addNode(finalX, finalY)
        return
      }

      if (selectedNodeId !== null && e.target.name() === 'bg') {
        patchNode(selectedNodeId, { x: finalX, y: finalY })
        selectNode(null)
      }
    },
    [vp, editMode, selectedNodeId, snapState, addNode, patchNode, selectNode, view],
  )

  const handleNodeDragEnd = useCallback(
    (nodeId: number, e: KonvaEventObject<DragEvent>) => {
      if (!vp) return
      const pos = { x: e.target.x(), y: e.target.y() }
      const [dataX, dataY] = canvasToData(vp, pos.x, pos.y)
      patchNode(nodeId, { x: dataX, y: dataY })
    },
    [vp, patchNode],
  )

  if (!layout || !vp || !width || !height) {
    return <div ref={containerRef} className="canvas-container" style={{ flex: 1 }} />
  }

  const carryPoints = carryNodes.flatMap((n) => dataToCanvas(vp, n.x, n.y))
  const returnPoints = returnNodes.flatMap((n) => dataToCanvas(vp, n.x, n.y))

  return (
    <div ref={containerRef} className="canvas-container" style={{ flex: 1, position: 'relative' }}>
      <Stage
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
            <Rect name="bg" x={0} y={0} width={width} height={height} fill="transparent" />

            <Text x={vp.pad} y={height - 18} text="X (m)" fontSize={11} fill="#5C635E" />
            <Text x={4} y={vp.pad} text="Y (m)" fontSize={11} fill="#5C635E" rotation={-90} offsetY={-4} />

            {carryPoints.length >= 4 && (
              <Line points={carryPoints} stroke={C_CARRY} strokeWidth={2} lineCap="round" lineJoin="round" />
            )}
            {returnPoints.length >= 4 && (
              <Line points={returnPoints} stroke={C_RETURN} strokeWidth={2} dash={[8, 4]} lineCap="round" />
            )}

            {connectors.map((c, idx) => {
              const source = nodes.find((n) => n.id === c.sourceId)
              const target = nodes.find((n) => n.id === c.targetId)
              if (!source || !target) return null
              const [sx, sy] = dataToCanvas(vp, source.x, source.y)
              const [tx, ty] = dataToCanvas(vp, target.x, target.y)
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

            {nodes.map((n) => {
              const [cx, cy] = dataToCanvas(vp, n.x, n.y)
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
                    e.target.getStage()!.container().style.cursor = 'grab'
                  }}
                  onMouseLeave={(e) => {
                    e.target.getStage()!.container().style.cursor =
                      editMode === 'add-node' ? 'crosshair' : 'default'
                  }}
                />
              )
            })}
          </Group>
        </Layer>
      </Stage>
      <div className="view-label">Top View (Plan)</div>
    </div>
  )
}
