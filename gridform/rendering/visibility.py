"""Conservative visibility of consecutive triangle ranges in the GPU buffer."""

import numpy as np


class Visibility:
    # Bound draw-call count on very large imports. Chunks never split triangles.
    def __init__(self, data):
        self.chunk = 3 * max(1024, (len(data) + 767) // 768)
        starts = np.arange(0, len(data), self.chunk)
        self.low = np.minimum.reduceat(data[:, :3], starts, axis=0).astype(float)
        self.high = np.maximum.reduceat(data[:, :3], starts, axis=0).astype(float)

    def extend(self, first, data):
        # Adjacent slots can share a chunk. Expanding is safe until the next rebuild.
        start = first // self.chunk
        end = (first + len(data) - 1) // self.chunk + 1
        self.low[start:end] = np.minimum(self.low[start:end], data[:, :3].min(0))
        self.high[start:end] = np.maximum(self.high[start:end], data[:, :3].max(0))

    def visible(self, vp):
        planes = np.vstack((vp[3] + vp[:3], vp[3] - vp[:3]))
        normals = planes[:, :3].T
        farthest = (
            self.high @ np.maximum(normals, 0)
            + self.low @ np.minimum(normals, 0)
            + planes[:, 3]
        )
        return (farthest >= -0.05).all(axis=1)

    def ranges(self, mask, first, count):
        end = first + count
        start = first // self.chunk
        active = mask[start : (end - 1) // self.chunk + 1]
        if active.all():
            yield first, count
        elif active.any():
            bounds = np.flatnonzero(np.diff(active, prepend=False, append=False))
            for a, b in bounds.reshape(-1, 2):
                lo = max(first, int(start + a) * self.chunk)
                hi = min(end, int(start + b) * self.chunk)
                yield lo, hi - lo
