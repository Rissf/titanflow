import { create } from 'zustand'
import type { LayoutData, EditMode, SnapState } from '../types'
import * as api from '../api'

interface ConveyorState {
  layout: LayoutData | null
  selectedNodeId: number | null
  editMode: EditMode
  snapState: SnapState | null
  isLoading: boolean
  error: string | null
  addNodeStrand: number   // 0=carry, 1=return
  addNodeTag: string      // '' or a NodeTag value

  // Actions
  loadLayout: () => Promise<void>
  uploadCSV: (file: File) => Promise<void>
  setLayout: (layout: LayoutData) => void
  selectNode: (id: number | null) => void
  setEditMode: (mode: EditMode) => void
  setSnapState: (snap: SnapState | null) => void
  setAddNodeConfig: (strand: number, tag: string) => void
  patchNode: (id: number, fields: { x?: number; y?: number; z?: number; tags?: string[] }) => Promise<void>
  addNode: (x: number, y: number, z?: number) => Promise<void>
  deleteNode: (id: number) => Promise<void>
}

export const useConveyorStore = create<ConveyorState>((set, get) => ({
  layout: null,
  selectedNodeId: null,
  editMode: 'idle',
  snapState: null,
  isLoading: false,
  error: null,
  addNodeStrand: 0,
  addNodeTag: '',

  loadLayout: async () => {
    set({ isLoading: true, error: null })
    try {
      const layout = await api.fetchLayout()
      set({ layout, isLoading: false })
    } catch (e) {
      set({ error: String(e), isLoading: false })
    }
  },

  uploadCSV: async (file: File) => {
    set({ isLoading: true, error: null })
    try {
      const layout = await api.uploadCSV(file)
      set({ layout, selectedNodeId: null, editMode: 'idle', isLoading: false })
    } catch (e) {
      set({ error: String(e), isLoading: false })
    }
  },

  setLayout: (layout) => set({ layout }),

  selectNode: (id) => set({ selectedNodeId: id }),

  setEditMode: (mode) => set({ editMode: mode }),

  setSnapState: (snap) => set({ snapState: snap }),

  setAddNodeConfig: (strand, tag) => set({ addNodeStrand: strand, addNodeTag: tag }),

  patchNode: async (id, fields) => {
    try {
      const layout = await api.patchNode(id, fields)
      set({ layout })
    } catch (e) {
      set({ error: String(e) })
    }
  },

  addNode: async (x, y, z) => {
    const { addNodeStrand, addNodeTag } = get()
    try {
      const layout = await api.addNode(x, y, z, addNodeStrand, addNodeTag ? [addNodeTag] : undefined)
      set({ layout, editMode: 'idle' })
    } catch (e) {
      set({ error: String(e) })
    }
  },

  deleteNode: async (id) => {
    const { selectedNodeId } = get()
    try {
      const layout = await api.deleteNode(id)
      set({
        layout,
        selectedNodeId: selectedNodeId === id ? null : selectedNodeId,
      })
    } catch (e) {
      set({ error: String(e) })
    }
  },
}))
