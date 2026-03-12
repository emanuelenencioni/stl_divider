# AGENTS.md - Coding Agent Guidelines for stl_divider

## Project Overview

Single-file Python 3 CLI tool that slices (dices) an STL 3D model into a grid
of rectangular tiles along the X and Y axes, with optional rescaling. The output
tiles are saved as individual STL files.

**Entry point:** `stl_divider.py`

## Dependencies

Runtime dependencies (not declared in any manifest file):

- `trimesh` - 3D mesh loading, slicing, exporting
- `numpy` - numerical/array operations
- `tqdm` - progress bars

Install manually:

```bash
pip install trimesh numpy tqdm
```

There is no `requirements.txt`, `pyproject.toml`, or `setup.py`. If you add
dependencies, create a `requirements.txt` or `pyproject.toml`.

## Environment

Use the `base` conda environment for running and testing on this machine:

```bash
conda activate base
```

## Build / Run / Test Commands

### Running the tool

```bash
python stl_divider.py <filename.stl> <size_x> <size_y> [scale_factor]
```

- `size_x`, `size_y`: tile dimensions (floats)
- `scale_factor`: optional, defaults to 1.0

Output goes to `output_parts/` directory.

### Tests

There are no tests. No test framework is configured.

If adding tests, use `pytest`:

```bash
# Install
pip install pytest

# Run all tests
pytest

# Run a single test file
pytest tests/test_example.py

# Run a single test function
pytest tests/test_example.py::test_function_name

# Run with verbose output
pytest -v

# Run tests matching a keyword
pytest -k "keyword"
```

### Linting / Formatting

No linting or formatting tools are configured. Recommended setup:

```bash
# Install
pip install ruff

# Lint
ruff check .

# Format
ruff format .

# Lint and auto-fix
ruff check --fix .
```

## Code Style Guidelines

### File Structure

The project is a single script (`stl_divider.py`, ~80 lines). Follow this
structure when adding new files:

1. Imports
2. Function/class definitions
3. `if __name__ == "__main__":` guard at the bottom

### Imports

Current import order in the codebase (not strictly PEP 8):

```python
import trimesh          # third-party
import numpy as np      # third-party
import os               # stdlib
import sys              # stdlib
from tqdm import tqdm   # third-party
```

**Preferred order** (PEP 8 / isort convention - use this for new code):

1. Standard library imports (`os`, `sys`, `pathlib`, etc.)
2. Blank line
3. Third-party imports (`trimesh`, `numpy`, `tqdm`)
4. Blank line
5. Local/project imports

```python
import os
import sys

import numpy as np
import trimesh
from tqdm import tqdm
```

### Naming Conventions

- **Functions:** `snake_case` (e.g., `dice_stl_serial`)
- **Variables:** `snake_case` (e.g., `scale_factor`, `min_b`, `success_count`)
- **Constants:** `UPPER_SNAKE_CASE` (none currently exist, but use this pattern)
- **Files:** `snake_case.py`
- **Classes:** `PascalCase` (none currently exist, but use this pattern)

### Type Hints

The codebase does **not** use type hints. When adding new code, prefer adding
type annotations:

```python
def dice_stl_serial(
    input_file: str,
    size_x: float,
    size_y: float,
    scale_factor: float = 1.0,
) -> None:
```

### Error Handling

Current pattern: check preconditions, print error, return early. No exceptions
are raised, and no `try`/`except` blocks are used.

```python
if not os.path.exists(input_file):
    print(f"Error: File {input_file} not found.")
    return
```

For new code, prefer raising exceptions for programmatic errors and reserving
`print()` + early return for CLI-level user-facing messages:

```python
# In library/utility functions - raise exceptions
def load_mesh(path: str) -> trimesh.Trimesh:
    if not os.path.exists(path):
        raise FileNotFoundError(f"STL file not found: {path}")
    return trimesh.load(path, process=True)

# In CLI entry points - catch and print
if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
```

### Formatting

- **Indentation:** 4 spaces (no tabs)
- **Strings:** f-strings for interpolation (e.g., `f"Loading {input_file}..."`)
- **Line length:** No configured limit; keep lines under 100 characters
- **Trailing commas:** Not consistently used; prefer them in multi-line structures
- **Blank lines:** Two blank lines before top-level definitions (PEP 8)

### Output Directory

Tile output is hardcoded to `output_parts/`. The directory is created
automatically via `os.makedirs()` if it does not exist.

### NumPy Conventions

- Import as `np`: `import numpy as np`
- Use explicit `dtype=float` when creating arrays for plane definitions
- Use `np.eye(4)` for 4x4 transformation matrices
- Use `np.arange` for grid generation, `np.floor`/`np.ceil` for bounds

### Key Domain Concepts

- **Mesh:** A 3D model loaded from STL via `trimesh.load()`
- **Tile/Part:** A rectangular slice of the original mesh
- **Cutting planes:** Defined by origin point + normal vector; four planes per
  tile (min/max X, min/max Y)
- **Capping:** `cap=True` in `slice_mesh_plane` closes open faces after cutting
- **Bounds:** `mesh.bounds` returns `[min_corner, max_corner]` as 3D points

## Version Control

The repository is **not** git-initialized. If making changes, initialize git:

```bash
git init
git add .
git commit -m "Initial commit"
```

Add a `.gitignore` with at minimum:

```
__pycache__/
*.pyc
output_parts/
*.stl
```
