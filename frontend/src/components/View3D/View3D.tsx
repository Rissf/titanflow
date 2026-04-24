import React, { Suspense, useMemo, useRef, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, PerspectiveCamera, OrthographicCamera, Environment, Line } from '@react-three/drei'
import * as THREE from 'three'
import { useConveyorStore } from '../../store/conveyorStore'
import ConveyorPath from './ConveyorPath'
import NodeMarker from './NodeMarker'
import { getTaggedLoopConnectors } from '../pathConnections'

type CameraMode = 'perspective' | 'orthographic'

function SceneContent({ cameraMode }: { cameraMode: CameraMode }) {
  const layout = useConveyorStore((s) => s.layout)

  const nodes = layout?.nodes ?? []
  const connectors = useMemo(() => getTaggedLoopConnectors(nodes), [nodes])

  // Compute scene center for camera framing
  const center = useMemo(() => {
    if (nodes.length === 0) return new THREE.Vector3(0, 0, 0)
    const xs = nodes.map((n) => n.x)
    const ys = nodes.map((n) => n.y)
    const zs = nodes.map((n) => n.z)
    return new THREE.Vector3(
      (Math.min(...xs) + Math.max(...xs)) / 2,
      (Math.min(...zs) + Math.max(...zs)) / 2,
      -(Math.min(...ys) + Math.max(...ys)) / 2,
    )
  }, [nodes])

  const extents = useMemo(() => {
    if (nodes.length === 0) return 500
    const xs = nodes.map((n) => n.x)
    const ys = nodes.map((n) => n.y)
    const zs = nodes.map((n) => n.z)
    const spanX = Math.max(...xs) - Math.min(...xs)
    const spanY = Math.max(...ys) - Math.min(...ys)
    const spanZ = Math.max(...zs) - Math.min(...zs)
    return Math.max(spanX, spanY, spanZ, 100)
  }, [nodes])

  const camDist = extents * 0.8

  return (
    <>
      {cameraMode === 'perspective' ? (
        <PerspectiveCamera
          makeDefault
          position={[center.x + camDist * 0.6, center.y + camDist * 0.4, center.z + camDist * 0.6]}
          fov={45}
          near={1}
          far={extents * 20}
        />
      ) : (
        <OrthographicCamera
          makeDefault
          position={[center.x, center.y + extents, center.z]}
          zoom={0.8}
          near={-extents * 10}
          far={extents * 10}
        />
      )}

      <OrbitControls target={[center.x, center.y, center.z]} makeDefault />

      {/* Lighting */}
      <ambientLight intensity={0.6} />
      <directionalLight position={[extents, extents * 0.8, extents * 0.5]} intensity={1.2} castShadow />
      <directionalLight position={[-extents * 0.5, extents * 0.3, -extents * 0.3]} intensity={0.4} />



      {/* Conveyor paths */}
      <ConveyorPath nodes={nodes} strand={0} />
      <ConveyorPath nodes={nodes} strand={1} />

      {/* Tag-driven crossover links to close the carry/return loop visually */}
      {connectors.map((c, idx) => {
        const source = nodes.find((n) => n.id === c.sourceId)
        const target = nodes.find((n) => n.id === c.targetId)
        if (!source || !target) return null
        return (
          <Line
            key={`connector-${idx}`}
            points={[
              new THREE.Vector3(source.x, source.z, -source.y),
              new THREE.Vector3(target.x, target.z, -target.y),
            ]}
            color="#5A5F66"
            lineWidth={1.5}
          />
        )
      })}

      {/* Node markers — view-only, no selection */}
      {nodes.map((n) => (
        <NodeMarker
          key={n.id}
          node={n}
        />
      ))}
    </>
  )
}

export default function View3D() {
  const [cameraMode, setCameraMode] = useState<CameraMode>('perspective')

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%', background: '#F5F6F7' }}>
      <Canvas shadows gl={{ antialias: true, alpha: false }} style={{ width: '100%', height: '100%' }}>
        <Suspense fallback={null}>
          <SceneContent cameraMode={cameraMode} />
        </Suspense>
      </Canvas>

      {/* Camera toggle overlay */}
      <div
        style={{
          position: 'absolute',
          top: 10,
          right: 10,
          display: 'flex',
          gap: 4,
          background: 'rgba(0,11,72,0.85)',
          borderRadius: 6,
          padding: '4px 8px',
        }}
      >
        {(['perspective', 'orthographic'] as const).map((mode) => (
          <button
            key={mode}
            onClick={() => setCameraMode(mode)}
            style={{
              background: cameraMode === mode ? '#084AFF' : 'transparent',
              color: 'white',
              border: 'none',
              borderRadius: 4,
              padding: '2px 8px',
              fontSize: 11,
              cursor: 'pointer',
              fontFamily: 'Voith, sans-serif',
              textTransform: 'capitalize',
            }}
          >
            {mode === 'perspective' ? 'Persp' : 'Ortho'}
          </button>
        ))}
      </div>

      <div className="view-label">3D View</div>
    </div>
  )
}
