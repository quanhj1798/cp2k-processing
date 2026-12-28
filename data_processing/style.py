import decimal
import pathlib

import ase.io
import numpy
import pandas
import pymatgen.core
import scipy.spatial.transform


DECIMAL_PRECISION = 28
CIF_FILE_NAME = 'structure.cif'
OUT_FILE_NAME = 'out'
ENER_FILE_NAME = 'MD-1.ener'
XYZ_FILE_NAME = 'MD-pos-1.xyz'


class PhysicalConstant:
    atomic_mass_to_density = decimal.Decimal('1.66053878200000E+00')
    square_angstrom_to_square_centimeter = 1.0e-16


class AtomTemplate:
    hydrogen = pymatgen.core.Molecule(['H'], [[0.0000, 0.0000, 0.0000]])
    oxygen = pymatgen.core.Molecule(['O'], [[0.0000, 0.0000, 0.0000]])
    vanadium = pymatgen.core.Molecule(['V'], [[0.0000, 0.0000, 0.0000]])
    zinc = pymatgen.core.Molecule(['Zn'], [[0.0000, 0.0000, 0.0000]])


class MoleculeTemplate:
    water = pymatgen.core.Molecule(
        ['O', 'H', 'H'],
        [
            [0.0000,  0.0000, 0.0000],
            [0.5859,  0.7570, 0.0000],
            [0.5859, -0.7570, 0.0000],
        ],
    )
    hydronium = pymatgen.core.Molecule(
        ['O', 'H', 'H', 'H'],
        [
            [ 0.0000,  0.0000, 0.0000],
            [ 0.0000,  0.9600, 0.2000],
            [ 0.8310, -0.4800, 0.2000],
            [-0.8310, -0.4800, 0.2000],
        ],
    )
    sulfate = pymatgen.core.Molecule(
        ['S', 'O', 'O', 'O', 'O'],
        [
            [ 0.0000,  0.0000,  0.0000],
            [ 1.4700,  0.0000,  0.0000],
            [-0.4900,  1.3859,  0.0000],
            [-0.4900, -0.6929,  1.2001],
            [-0.4900, -0.6929, -1.2001],
        ],
    )


def apply_style():
    decimal.getcontext().prec = DECIMAL_PRECISION


def parse_md_out_file(directory_path):
    file_path_out = pathlib.Path(directory_path) / OUT_FILE_NAME
    out_records = []
    current_record = {}
    with open(
        file_path_out,
        'r',
        encoding='utf-8',
        errors='ignore',
    ) as out_file:
        for raw_line in out_file:
            if raw_line.startswith(' MD| Step number'):
                current_record = {'step': int(raw_line.split()[-1])}
            elif raw_line.startswith(' MD| Pressure [bar]'):
                current_record['pressure'] = decimal.Decimal(
                    raw_line.split()[-2]
                )
            elif raw_line.startswith(' MD| Cell volume [ang^3]'):
                current_record['cell_volume'] = decimal.Decimal(
                    raw_line.split()[-2]
                )
            elif raw_line.startswith(' MD| Cell lengths [ang]'):
                tokens = raw_line.split()
                current_record['cell_length_a'] = decimal.Decimal(tokens[4])
                current_record['cell_length_b'] = decimal.Decimal(tokens[5])
                current_record['cell_length_c'] = decimal.Decimal(tokens[6])
                if len(current_record) == 6:
                    out_records.append(current_record)
                    current_record = {}
    out_table = pandas.DataFrame(
        out_records,
        columns=[
            'step',
            'pressure',
            'cell_volume',
            'cell_length_a',
            'cell_length_b',
            'cell_length_c',
        ],
    )
    return out_table.drop_duplicates(
        subset=['step'],
        keep='last',
    ).reset_index(drop=True)


def parse_opt_out_file(directory_path):
    file_path_out = pathlib.Path(directory_path) / OUT_FILE_NAME
    out_records = []
    current_record = {}
    latest_total_energy = None
    with open(
        file_path_out,
        'r',
        encoding='utf-8',
        errors='ignore',
    ) as out_file:
        for raw_line in out_file:
            if raw_line.startswith(' ENERGY| Total FORCE_EVAL'):
                latest_total_energy = decimal.Decimal(raw_line.split()[-1])
            elif raw_line.startswith(' OPT| Step number'):
                current_record = {'step': int(raw_line.split()[-1])}
                if latest_total_energy is not None:
                    current_record['total_energy'] = latest_total_energy
                    latest_total_energy = None
            elif (
                raw_line.startswith(' OPT| Total energy [hartree]')
                and 'total_energy' not in current_record
            ):
                current_record['total_energy'] = decimal.Decimal(
                    raw_line.split()[-1]
                )
            elif raw_line.startswith(' OPT| RMS gradient'):
                tokens = raw_line.split()
                if len(tokens) == 4:
                    current_record['root_mean_square_gradient'] = (
                        decimal.Decimal(tokens[-1])
                    )
                    if len(current_record) == 3:
                        out_records.append(current_record)
                        current_record = {}
    out_table = pandas.DataFrame(
        out_records,
        columns=[
            'step',
            'total_energy',
            'root_mean_square_gradient',
        ],
    )
    return out_table.drop_duplicates(
        subset=['step'],
        keep='last',
    ).reset_index(drop=True)


def parse_ener_file(directory_path):
    file_path_ener = pathlib.Path(directory_path) / ENER_FILE_NAME
    ener_table = pandas.read_csv(
        file_path_ener,
        header=0,
        sep=r'\s+',
        usecols=[0, 1, 3, 5],
        names=['step', 'time', 'temperature', 'conserved_quantity'],
        converters={
            'step': int,
            'time': decimal.Decimal,
            'temperature': decimal.Decimal,
            'conserved_quantity': decimal.Decimal,
        },
    )
    return ener_table.drop_duplicates(
        subset=['step'],
        keep='last',
    ).reset_index(drop=True)


def parse_xyz_file(directory_path, frame_slice=':'):
    file_path_xyz = pathlib.Path(directory_path) / XYZ_FILE_NAME
    raw_frames = ase.io.read(file_path_xyz, index=':')
    deduplicated_frames = {
        int(trajectory_frame.info['i']): trajectory_frame
        for trajectory_frame in raw_frames
    }
    unique_frames = list(deduplicated_frames.values())
    parsed_index = (
        ase.io.string2index(frame_slice)
        if isinstance(frame_slice, str)
        else frame_slice
    )
    selected_frames = unique_frames[parsed_index]
    if not isinstance(selected_frames, list):
        return [selected_frames]
    return selected_frames


# 传入原子序号或序号列表时按 Python 规范从 0 起始（即 CP2K 原子序号减 1）
def resolve_atom_indices(structure, atom_selection):
    if isinstance(atom_selection, str):
        return [
            site_index
            for site_index, site in enumerate(structure)
            if site.specie.symbol == atom_selection
        ]
    if isinstance(atom_selection, int):
        return [atom_selection]
    return [int(atom_index) for atom_index in atom_selection]


def eliminate_target_periodicity(
    cartesian_positions,
    lattice_matrix,
    center_atom_indices,
    target_atom_indices,
):
    inverse_lattice_matrix = numpy.linalg.inv(lattice_matrix)
    fractional_image_shifts = numpy.stack(
        numpy.meshgrid([-1, 0, 1], [-1, 0, 1], [-1, 0, 1], indexing='ij'),
        axis=-1,
    ).reshape(-1, 3)
    cartesian_image_shifts = fractional_image_shifts @ lattice_matrix

    wrapped_positions = (
        (cartesian_positions @ inverse_lattice_matrix) % 1.0
    ) @ lattice_matrix
    center_positions = wrapped_positions[center_atom_indices]
    expanded_target_positions = (
        wrapped_positions[target_atom_indices][:, None, :]
        + cartesian_image_shifts[None, :, :]
    ).reshape(-1, 3)
    return center_positions, expanded_target_positions


def calculate_mean_squared_displacement(
    trajectory_frames,
    atom_indices,
):
    frame_count = len(trajectory_frames)
    maximum_lag_frames = max(frame_count // 2, 1)
    displacement_values = numpy.zeros(maximum_lag_frames)
    if frame_count == 0 or len(atom_indices) == 0:
        return displacement_values

    unwrapped_positions = numpy.array([
        trajectory_frame.get_positions()
        for trajectory_frame in trajectory_frames
    ])
    centers_of_mass = numpy.array([
        trajectory_frame.get_center_of_mass()
        for trajectory_frame in trajectory_frames
    ])
    selected_positions = (
        unwrapped_positions[:, atom_indices, :]
        - centers_of_mass[:, None, :]
    )
    for lag_frame in range(1, maximum_lag_frames):
        position_differences = (
            selected_positions[lag_frame:] - selected_positions[:-lag_frame]
        )
        squared_displacements = numpy.sum(position_differences**2, axis=-1)
        displacement_values[lag_frame] = numpy.mean(squared_displacements)
    return displacement_values


def rotate_molecule_randomly(molecule, anchor=None):
    if len(molecule) <= 1:
        return molecule
    rotation_vector = scipy.spatial.transform.Rotation.random().as_rotvec()
    rotation_angle = float(numpy.linalg.norm(rotation_vector))
    if rotation_angle > 0.0:
        molecule.rotate_sites(
            theta=rotation_angle,
            axis=rotation_vector,
            anchor=anchor,
        )
    return molecule


def append_molecule_at_fractional_coordinates(
    structure,
    molecule,
    target_fractional_coordinates,
    enable_random_rotation=True,
):
    inserted_molecule = molecule.copy()
    if enable_random_rotation:
        rotate_molecule_randomly(inserted_molecule)
    target_cartesian_coordinates = structure.lattice.get_cartesian_coords(
        target_fractional_coordinates
    )
    inserted_molecule.translate_sites(vector=target_cartesian_coordinates)
    for molecule_site in inserted_molecule:
        structure.append(
            species=molecule_site.species,
            coords=molecule_site.coords,
            coords_are_cartesian=True,
            properties=molecule_site.properties,
        )


def hydrogenate_crystal_water(
    structure,
    cutoff_radius=2.5,
    enable_random_rotation=True,
):
    isolated_oxygen_indices = []
    isolated_oxygen_fractional_coordinates = []
    for site_index, site in enumerate(structure):
        if site.specie.symbol != 'O':
            continue
        neighbor_sites = structure.get_neighbors(site=site, r=cutoff_radius)
        if not neighbor_sites:
            isolated_oxygen_indices.append(site_index)
            isolated_oxygen_fractional_coordinates.append(
                site.frac_coords.copy()
            )
    if isolated_oxygen_indices:
        structure.remove_sites(isolated_oxygen_indices)
        for fractional_coordinates in isolated_oxygen_fractional_coordinates:
            append_molecule_at_fractional_coordinates(
                structure=structure,
                molecule=MoleculeTemplate.water,
                target_fractional_coordinates=fractional_coordinates,
                enable_random_rotation=enable_random_rotation,
            )
    return len(isolated_oxygen_indices)
