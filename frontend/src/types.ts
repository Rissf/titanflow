// Shared domain types mirroring the Python node-link format

export interface ConveyorNode {
  id: number
  x: number
  y: number
  z: number
  strand: number   // 0 = carry, 1 = return
  tags: string[]
}

export interface ConveyorLink {
  source: number
  target: number
}

export interface LayoutData {
  nodes: ConveyorNode[]
  links: ConveyorLink[]
  /** Unwrapped XZ profile: [[cumulative_arc_length, z], ...] one entry per node */
  unwrapped_profile: [number, number][]
}

export interface LayoutStats {
  total_nodes: number
  carry_nodes: number
  return_nodes: number
  total_length_m: number
  elevation_min_m: number
  elevation_max_m: number
}

export type EditMode = 'idle' | 'add-node'

export interface SnapState {
  x: number
  y: number
  kind: 'endpoint' | 'midpoint'
  nodeIndex: number
}
