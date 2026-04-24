import type { ConveyorNode, SnapState } from '../types'

const SNAP_THRESHOLD_FRACTION = 0.025 // 2.5% of visible range

export interface SnapInput {
  cursorDataX: number
  cursorDataY: number
  nodes: ConveyorNode[]
  /** xs and ys of the nodes in the current view (data coords) */
  nodeXs: number[]
  nodeYs: number[]
  xRange: [number, number]
  yRange: [number, number]
}

export function findSnap(input: SnapInput): SnapState | null {
  const { cursorDataX, cursorDataY, nodes, nodeXs, nodeYs, xRange, yRange } = input

  const threshX = Math.abs(xRange[1] - xRange[0]) * SNAP_THRESHOLD_FRACTION
  const threshY = Math.abs(yRange[1] - yRange[0]) * SNAP_THRESHOLD_FRACTION
  const threshold = Math.max(threshX, threshY)

  let bestDist = Infinity
  let best: SnapState | null = null

  for (let i = 0; i < nodeXs.length; i++) {
    const dx = nodeXs[i] - cursorDataX
    const dy = nodeYs[i] - cursorDataY
    const dist = Math.sqrt(dx * dx + dy * dy)
    if (dist < threshold && dist < bestDist) {
      bestDist = dist
      best = {
        x: nodeXs[i],
        y: nodeYs[i],
        kind: 'endpoint',
        nodeIndex: nodes[i].id,
      }
    }
  }

  return best
}
