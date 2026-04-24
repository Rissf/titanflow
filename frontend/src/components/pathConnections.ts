import type { ConveyorNode } from '../types'

export interface LoopConnector {
  sourceId: number
  targetId: number
}

function hasAllTags(node: ConveyorNode, tags: string[]): boolean {
  return tags.every((tag) => node.tags.includes(tag))
}

function findNode(
  nodes: ConveyorNode[],
  strand: 0 | 1,
  requiredTags: string[],
  excludedTags: string[] = [],
): ConveyorNode | undefined {
  return nodes.find(
    (node) =>
      node.strand === strand &&
      hasAllTags(node, requiredTags) &&
      excludedTags.every((tag) => !node.tags.includes(tag)),
  )
}

export function getTaggedLoopConnectors(nodes: ConveyorNode[]): LoopConnector[] {
  const carryEndJunction = findNode(nodes, 0, ['end', 'junction'])
  const returnJunction = findNode(nodes, 1, ['junction'], ['anchor'])
  const returnJunctionAnchor = findNode(nodes, 1, ['junction', 'anchor'])
  const carryStart = findNode(nodes, 0, ['start'])

  const connectors: LoopConnector[] = []

  if (carryEndJunction && returnJunction) {
    connectors.push({ sourceId: carryEndJunction.id, targetId: returnJunction.id })
  }

  if (returnJunctionAnchor && carryStart) {
    connectors.push({ sourceId: returnJunctionAnchor.id, targetId: carryStart.id })
  }

  return connectors
}
