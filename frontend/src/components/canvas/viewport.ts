// Shared coordinate-transform helpers for Konva canvas views

export interface Viewport {
  xMin: number
  xMax: number
  yMin: number
  yMax: number
  /** canvas pixel width */
  width: number
  /** canvas pixel height */
  height: number
  /** padding in px on each side */
  pad: number
}

export function dataToCanvas(vp: Viewport, dataX: number, dataY: number): [number, number] {
  const { xMin, xMax, yMin, yMax, width, height, pad } = vp
  const drawW = width - 2 * pad
  const drawH = height - 2 * pad
  const cx = pad + ((dataX - xMin) / (xMax - xMin)) * drawW
  // Y axis is inverted (data increases upward, canvas downward)
  const cy = pad + ((yMax - dataY) / (yMax - yMin)) * drawH
  return [cx, cy]
}

export function canvasToData(vp: Viewport, canvasX: number, canvasY: number): [number, number] {
  const { xMin, xMax, yMin, yMax, width, height, pad } = vp
  const drawW = width - 2 * pad
  const drawH = height - 2 * pad
  const dataX = xMin + ((canvasX - pad) / drawW) * (xMax - xMin)
  const dataY = yMax - ((canvasY - pad) / drawH) * (yMax - yMin)
  return [dataX, dataY]
}

/** Build a Viewport from data bounds, automatically adding 5% margin. */
export function buildViewport(
  xs: number[],
  ys: number[],
  width: number,
  height: number,
  pad = 40,
): Viewport {
  if (xs.length === 0) {
    return { xMin: -1, xMax: 1, yMin: -1, yMax: 1, width, height, pad }
  }
  const xMin = Math.min(...xs)
  const xMax = Math.max(...xs)
  const yMin = Math.min(...ys)
  const yMax = Math.max(...ys)
  const xSpan = xMax - xMin || 1
  const ySpan = yMax - yMin || 1
  return {
    xMin: xMin - xSpan * 0.05,
    xMax: xMax + xSpan * 0.05,
    yMin: yMin - ySpan * 0.05,
    yMax: yMax + ySpan * 0.05,
    width,
    height,
    pad,
  }
}
