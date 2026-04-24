import React, { useRef } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import type { ConveyorNode } from '../../types'

const TAG_COLORS: Record<string, string> = {
  tail: '#198662',
  head: '#198662',
  pulley: '#7A3ED0',
  motor: '#7A3ED0',
  feed: '#FF9800',
  discharge: '#FF9800',
  takeup: '#E91E63',
}

const DEFAULT_COLOR = '#88A8FF'
const SELECTED_COLOR = '#ff7f0e'
const CARRY_COLOR = '#021B80'
const RETURN_COLOR = '#d62728'

interface Props {
  node: ConveyorNode
  isSelected?: boolean
  onSelect?: (id: number) => void
}

export default function NodeMarker({ node, isSelected = false, onSelect }: Props) {
  const meshRef = useRef<THREE.Mesh>(null)

  // Pick color: tag > selected > strand
  const tagColor = node.tags.length > 0 ? (TAG_COLORS[node.tags[0]] ?? DEFAULT_COLOR) : null
  const color = isSelected ? SELECTED_COLOR : tagColor ?? (node.strand === 0 ? CARRY_COLOR : RETURN_COLOR)
  const radius = isSelected ? 5 : 3.5

  // Subtle pulse on selected node
  useFrame((_, delta) => {
    if (isSelected && meshRef.current) {
      const t = Date.now() / 500
      meshRef.current.scale.setScalar(1 + 0.12 * Math.sin(t))
    } else if (meshRef.current) {
      meshRef.current.scale.setScalar(1)
    }
  })

  return (
    <mesh
      ref={meshRef}
      position={[node.x, node.z, -node.y]}
      onClick={onSelect ? (e) => {
        e.stopPropagation()
        onSelect(node.id)
      } : undefined}
      onPointerOver={onSelect ? (e) => {
        e.stopPropagation()
        document.body.style.cursor = 'pointer'
      } : undefined}
      onPointerOut={onSelect ? () => {
        document.body.style.cursor = 'default'
      } : undefined}
    >
      <sphereGeometry args={[radius, 16, 16]} />
      <meshStandardMaterial color={color} roughness={0.3} metalness={0.2} />
      {isSelected && (
        <Html distanceFactor={200} style={{ pointerEvents: 'none' }}>
          <div
            style={{
              background: 'rgba(0,11,72,0.85)',
              color: 'white',
              padding: '2px 6px',
              borderRadius: 4,
              fontSize: 11,
              whiteSpace: 'nowrap',
              fontFamily: 'Voith, sans-serif',
            }}
          >
            #{node.id} ({node.x.toFixed(1)}, {node.y.toFixed(1)}, {node.z.toFixed(1)})
            {node.tags.length > 0 && <> · {node.tags.join(', ')}</>}
          </div>
        </Html>
      )}
    </mesh>
  )
}
