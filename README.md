# STL Divider

Slice an STL model into a 2D grid of rectangular tiles on the X/Y plane,
exporting each non-empty tile as an individual STL file.

This tool is useful when a large model must be split into smaller printable,
inspectable, or processable chunks.

## What This Script Does

- Loads an input STL mesh.
- Optionally applies a uniform scale factor.
- Optionally auto-aligns the current mesh to a previously saved XY reference
	center.
- Builds an X/Y grid based on the mesh bounds and the tile size.
- Clips geometry tile-by-tile using cutting planes.
- Exports only non-empty tiles as STL files.

The entry point is `stl_divider.py`.

## Requirements

Python 3.10+ recommended.

Install runtime dependencies:

```bash
pip install trimesh numpy tqdm
```

## Usage

```bash
python stl_divider.py <filename.stl> <size_x> <size_y> [scale] [--save-ref]
```

### Positional Arguments

- `filename`: Path to input STL file.
- `size_x`: Tile width along X axis (float).
- `size_y`: Tile height along Y axis (float).
- `scale`: Optional uniform scale factor (float, default `1.0`).

### Optional Flags

- `--save-ref`: Saves the current model center (XY) as the alignment
	reference in `.alignment_ref`.

## Alignment Reference Workflow

The script supports consistent alignment across multiple runs/models using a
saved reference center in `.alignment_ref`.

1. Run once on your reference model with `--save-ref`.
2. Run on other models without `--save-ref`.
3. If `.alignment_ref` is found, the mesh is auto-shifted in XY to match the
	 saved center.

Example:

```bash
# 1) Save reference from a baseline model
python stl_divider.py baseline.stl 230 230 --save-ref

# 2) Slice another model aligned to the same XY center
python stl_divider.py variant.stl 230 230
```

If no `.alignment_ref` file exists and `--save-ref` is not used, slicing still
runs, but no alignment is applied.

## Output

- Output directory: `output_parts/` (created automatically if missing)
- File pattern: `part_x<tile_x>_y<tile_y>.stl`
- Only tiles containing geometry are exported.

Example file names:

- `part_x-690.00_y-230.00.stl`
- `part_x0.00_y460.00.stl`

## Notes on Implementation

- The mesh is split into disconnected bodies before slicing. Each body is cut
	independently to avoid malformed capping when multiple disconnected regions
	are intersected in one pass.
- Grid coordinates are generated with a float-safe helper to avoid boundary
	drift from `np.arange` floating-point behavior.
- A bounding-box pre-filter skips bodies that cannot intersect the current
	tile, improving performance.

## Examples

```bash
# Basic slicing
python stl_divider.py model.stl 200 200

# Slicing with scale factor
python stl_divider.py model.stl 200 200 0.5

# Save alignment reference while slicing
python stl_divider.py model.stl 200 200 1.0 --save-ref
```

## Troubleshooting

- `Error: File '<name>' not found.`
	- Verify the path to the STL file.
- No tiles exported
	- Check tile sizes and model scale.
	- Verify the model contains valid geometry.
- Unexpected alignment
	- Remove `.alignment_ref` to disable auto-alignment, or regenerate it with a
		new reference model.

## Limitations

- Input is expected to be STL mesh data.
- Output folder is currently fixed to `output_parts/`.
- Processing is serial (single-process), with progress shown via `tqdm`.

## Quick Help

```bash
python stl_divider.py -h
```
