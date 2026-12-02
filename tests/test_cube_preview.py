import numpy as np
import pytest
from pymatgen.core import Lattice, Structure
from pymatgen.io.common import VolumetricData

from aiidalab_qe_pp.app.utils import resized_cube_files


@pytest.mark.parametrize(
    ("shape", "strides"),
    [
        ((36, 36, 36), (4, 4, 4)),
        ((18, 20, 24), (3, 5, 4)),
        ((7, 11, 13), (1, 1, 1)),
        ((1, 2, 3), (1, 2, 3)),
    ],
)
def test_preview_preserves_signed_samples_and_cell_coordinates(tmp_path, shape, strides):
    # Tilted lattice vectors have a 0.1 A grid spacing on every axis.
    directions = np.array([[1, 0, 0], [0.6, 0.8, 0], [0, 0, 1]])
    cell = directions * (0.1 * np.array(shape))[:, None]
    structure = Structure(Lattice(cell), ["Si"], [[0, 0, 0]])
    data = np.arange(np.prod(shape), dtype=float).reshape(shape) - np.prod(shape) / 2
    filename = tmp_path / "aiida.fileout"
    VolumetricData(structure, {"total": data}).to_cube(filename)
    original = VolumetricData.from_cube(filename)
    before = filename.read_bytes()

    result = np.asarray(resized_cube_files(tmp_path)["aiida_fileout"])

    np.testing.assert_array_equal(
        result, original.data["total"][::strides[0], ::strides[1], ::strides[2]]
    )
    # The viewer uses cell / preview_shape: it must equal the old grid step
    # multiplied by the exact stride, including the skewed vector.
    np.testing.assert_allclose(
        original.structure.lattice.matrix / np.array(result.shape)[:, None],
        original.structure.lattice.matrix / np.array(shape)[:, None]
        * np.array(strides)[:, None],
    )
    assert filename.read_bytes() == before


def test_constant_cube_and_orbital_label(tmp_path):
    structure = Structure(Lattice.cubic(3.6), ["Si"], [[0, 0, 0]])
    data = np.full((36, 36, 36), -2.5)
    filename = tmp_path / "aiida.filplot_K001_B022aiida.fileout"
    VolumetricData(structure, {"total": data}).to_cube(filename)

    result = resized_cube_files(tmp_path)

    assert set(result) == {"K001_B022"}
    np.testing.assert_array_equal(result["K001_B022"], np.full((9, 9, 9), -2.5))
