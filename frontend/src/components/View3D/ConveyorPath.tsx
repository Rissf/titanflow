import React, { useMemo } from 'react'
import * as THREE from 'three'
import { Line } from '@react-three/drei'
import type { ConveyorNode } from '../../types'

interface Props {
  nodes: ConveyorNode[]
  strand: 0 | 1
}

const CARRY_COLOR = '#021B80'
const RETURN_COLOR = '#d62728'

export default function ConveyorPath({ nodes, strand }: Props) {
  const color = strand === 0 ? CARRY_COLOR : RETURN_COLOR
  const strandNodes = useMemo(() => nodes.filter((n) => n.strand === strand), [nodes, strand])

  const points = useMemo(
    () => strandNodes.map((n) => new THREE.Vector3(n.x, n.z, -n.y)),
    [strandNodes],
  )

  if (points.length < 2) return null

  return (
    <Line
      points={points}
      color={color}
      lineWidth={strand === 0 ? 2 : 1.5}
      dashed={strand === 1}
      dashSize={strand === 1 ? 10 : undefined}
      gapSize={strand === 1 ? 5 : undefined}
    />
  )
}
