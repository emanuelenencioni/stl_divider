import gc
import os
import sys

import numpy as np
import trimesh
from tqdm import tqdm


def _safe_grid(start: float, stop: float, step: float) -> np.ndarray:
    """Build a grid from start to stop (exclusive) by step, avoiding
    np.arange floating-point boundary issues."""
    n = int(np.round((stop - start) / step))
    return np.linspace(start, stop, n, endpoint=False)


def _slice_single_body(
    body: trimesh.Trimesh,
    planes: list,
) -> trimesh.Trimesh | None:
    """Apply a sequence of cutting planes to a single watertight body.

    Returns the resulting mesh fragment, or None if nothing remains.
    """
    temp = body
    for p_origin, p_normal in planes:
        temp = trimesh.intersections.slice_mesh_plane(
            mesh=temp,
            plane_normal=p_normal,
            plane_origin=p_origin,
            cap=True,
            process=True,
        )
        if temp is None or len(temp.faces) == 0:
            return None
    return temp


def dice_stl_serial(
    input_file: str,
    size_x: float,
    size_y: float,
    scale_factor: float = 1.0,
) -> None:
    if not os.path.exists(input_file):
        print(f"Error: File {input_file} not found.")
        return

    print(f"Loading {input_file}...")
    # force='mesh' guarantees a Trimesh even if the file contains a Scene
    mesh = trimesh.load(input_file, force="mesh", process=True)

    # --- RESCALING ---
    if scale_factor != 1.0:
        print(f"Rescaling model by {scale_factor * 100}%...")
        matrix = np.eye(4)
        matrix[:3, :3] *= scale_factor
        mesh.apply_transform(matrix)

    mesh.fix_normals()

    # Split into individual bodies so that capping works correctly on each
    # one.  When a cutting plane intersects multiple disconnected bodies at
    # once, trimesh's capping can bridge separate cross-sections into one
    # malformed polygon, producing wrong geometry.
    # Extract bounds before freeing the mesh
    min_b, max_b = mesh.bounds

    bodies = mesh.split()
    del mesh  # original mesh no longer needed; free its memory
    if len(bodies) > 1:
        print(f"Mesh contains {len(bodies)} separate bodies; slicing each independently.")

    # Pre-compute per-body bounds once, outside the tile loop
    body_bounds = [body.bounds for body in bodies]

    output_folder = "output_parts"
    os.makedirs(output_folder, exist_ok=True)

    # Calculate Grid — use _safe_grid to avoid np.arange float issues
    x_start = np.floor(min_b[0] / size_x) * size_x
    x_stop = np.ceil(max_b[0] / size_x) * size_x
    y_start = np.floor(min_b[1] / size_y) * size_y
    y_stop = np.ceil(max_b[1] / size_y) * size_y

    x_grid = _safe_grid(x_start, x_stop, size_x)
    y_grid = _safe_grid(y_start, y_stop, size_y)

    work_items = [(x, y) for x in x_grid for y in y_grid]
    print(f"Total tiles to check: {len(work_items)}")

    success_count = 0

    # Process sequentially
    for tile_idx, (x, y) in enumerate(tqdm(work_items, desc="Dicing STL")):
        # Define the 4 cutting planes
        planes = [
            (np.array([x, 0, 0], dtype=float), np.array([1, 0, 0], dtype=float)),           # Min X
            (np.array([x + size_x, 0, 0], dtype=float), np.array([-1, 0, 0], dtype=float)), # Max X
            (np.array([0, y, 0], dtype=float), np.array([0, 1, 0], dtype=float)),           # Min Y
            (np.array([0, y + size_y, 0], dtype=float), np.array([0, -1, 0], dtype=float)), # Max Y
        ]

        # Slice each body independently, then merge the results for this tile
        tile_parts = []
        for body, (b_min, b_max) in zip(bodies, body_bounds):
            # Bounding-box pre-filter: skip bodies that lie entirely outside
            # this tile — slicing would produce an empty result anyway.
            if b_max[0] < x or b_min[0] > x + size_x \
                    or b_max[1] < y or b_min[1] > y + size_y:
                continue
            result = _slice_single_body(body, planes)
            if result is not None:
                tile_parts.append(result)

        if tile_parts:
            if len(tile_parts) == 1:
                tile_mesh = tile_parts[0]
            else:
                tile_mesh = trimesh.util.concatenate(tile_parts)
            tile_mesh.fix_normals()

            file_name = f"part_x{x:.2f}_y{y:.2f}.stl"
            save_path = os.path.join(output_folder, file_name)
            tile_mesh.export(save_path)
            success_count += 1
            del tile_mesh

        del tile_parts

        # Periodically nudge the GC to reclaim memory from trimesh internals
        if tile_idx % 100 == 0:
            gc.collect()

    print(f"\nDone! Successfully generated {success_count} solid parts in '{output_folder}'.")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python stl_divider.py <filename.stl> <size_x> <size_y> [scale_factor]")
    else:
        file_input = sys.argv[1]
        dim_x = float(sys.argv[2])
        dim_y = float(sys.argv[3])
        scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0

        dice_stl_serial(file_input, dim_x, dim_y, scale)
