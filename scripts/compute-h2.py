"""Recompute the H2 profile data. See data/README.md for definitions and versions."""
import os
for variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'

import csv
import json
import platform
from pathlib import Path
import numpy as np
import scipy
from scipy.linalg import eigh
import pyscf
from pyscf import ao2mo, dft, fci, gto, scf
from pyscf.lib import param

OUT = Path(__file__).resolve().parents[1] / 'data'
BASIS = 'cc-pvtz'
GRID = 4
R_VALUES = sorted([i/100 for i in range(40, 501, 5)] + [0.74])
Z_VALUES = np.arange(129) / 40  # Nonnegative half of the z axis, angstrom
METHODS = ('PBE', 'PBE0', 'FCI')


def mean_field(mol, xc=None):
    if xc:
        mf = dft.UKS(mol) if mol.spin else dft.RKS(mol)
        mf.xc = xc
        mf.grids.level = GRID
    else:
        mf = scf.HF(mol)
    mf.conv_tol = 1e-11
    mf.max_cycle = 100
    mf.chkfile = None
    mf.kernel()
    if not mf.converged or not np.isfinite(mf.e_tot):
        raise RuntimeError(f'{xc or "HF"} did not converge for {mol.atom}')
    return mf


def singlet(mol):
    """FCI with all spatial orbitals. Cross-check in the two-electron product basis."""
    hf = mean_field(mol)
    c = hf.mo_coeff
    n = c.shape[1]
    h = c.T @ hf.get_hcore() @ c
    eri = ao2mo.kernel(mol, c)
    solver = fci.direct_spin0.FCI(mol)
    solver.conv_tol = 1e-12
    solver.max_cycle = 100
    total, ci = solver.kernel(h, eri, n, mol.nelec, ecore=mol.energy_nuc())
    if not solver.converged or abs(solver.spin_square(ci, n, mol.nelec)[0]) > 1e-9:
        raise RuntimeError(f'Singlet FCI failed at {mol.atom}')
    dm = solver.make_rdm1(ci, n, mol.nelec)
    if abs(np.trace(dm) - 2) > 1e-9:
        raise ArithmeticError('Incorrect electron count')

    # H[ij,kl] = h[ik] delta[jl] + delta[ik] h[jl] + (ik|jl).
    # Use the whole alpha/beta product space, without the CI solver's symmetry restriction.
    two = ao2mo.restore(1, eri, n).transpose(0, 2, 1, 3).reshape(n*n, n*n)
    product = np.kron(h, np.eye(n)) + np.kron(np.eye(n), h) + two
    e, vectors = eigh(product, subset_by_index=[0, 0])
    diff = abs(e[0] + mol.energy_nuc() - total)
    v = vectors[:, 0].reshape(n, n)
    error_dm = np.max(np.abs(v @ v.T + v.T @ v - dm))
    if diff > 1e-9 or error_dm > 1e-5:
        raise ArithmeticError(f'Product-basis discrepancy {diff}, {error_dm} at {mol.atom}')

    coords = np.zeros((len(Z_VALUES), 3))
    coords[:, 2] = Z_VALUES / param.BOHR
    def density(xyz):
        mo = mol.eval_gto('GTOval_sph', xyz) @ c
        return np.einsum('pi,ij,pj->p', mo, dm, mo)
    rho = density(coords)
    if not np.allclose(rho, density(-coords), atol=1e-8, rtol=0) or np.min(rho) < -1e-12:
        raise ArithmeticError('Invalid axial density')
    return total, rho, float(diff), float(error_dm)


def save_csv(name, header, rows):
    with (OUT / name).open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def main():
    atom = gto.M(atom='H 0 0 0', spin=1, basis=BASIS, verbose=0)
    # For one electron the exact diagonalization of the one-electron problem gives FCI.
    refs = [mean_field(atom, name).e_tot for name in METHODS[:2]]
    refs.append(float(eigh(atom.intor('int1e_kin') + atom.intor('int1e_nuc'),
                           atom.intor('int1e_ovlp'), eigvals_only=True)[0]))
    print('Isolated atom / Eh:', refs, flush=True)
    energies, densities = [], []
    max_energy_error = max_dm_error = 0
    for i, r in enumerate(R_VALUES, 1):
        mol = gto.M(atom=[('H', (0, 0, -r/2)), ('H', (0, 0, r/2))], spin=0,
                    unit='Angstrom', basis=BASIS, symmetry='D2h', verbose=0)
        total = [mean_field(mol, name).e_tot for name in METHODS[:2]]
        e, rho, err, dm_err = singlet(mol)
        max_energy_error = max(max_energy_error, err)
        max_dm_error = max(max_dm_error, dm_err)
        total.append(e)
        de = [value - 2*atom_e for value, atom_e in zip(total, refs)]
        energies.append([f'{r:.2f}'] + [f'{x:.12f}' for x in total + de])
        densities.append([f'{r:.2f}'] + [f'{x:.12e}' for x in rho])
        print(f'{i}/{len(R_VALUES)}', *energies[-1], flush=True)
    OUT.mkdir(exist_ok=True)
    save_csv('h2-energies.csv', ['R_angstrom'] + [f'{m}_total_Eh' for m in METHODS] +
             [f'{m}_relative_Eh' for m in METHODS], energies)
    save_csv('h2-density.csv', ['R_angstrom'] + [f'z_{z:.3f}_angstrom' for z in Z_VALUES], densities)
    info = dict(python=platform.python_version(), pyscf=pyscf.__version__, scipy=scipy.__version__,
                numpy=np.__version__, libxc=dft.libxc.__version__, basis=BASIS, grid_level=GRID,
                bohr_in_angstrom=param.BOHR, isolated_H_Eh=dict(zip(METHODS, refs)),
                max_product_energy_difference_Eh=max_energy_error,
                max_product_1rdm_element_difference=max_dm_error)
    (OUT / 'h2-run.json').write_text(json.dumps(info, indent=2) + '\n')
    print(info)


if __name__ == '__main__':
    main()
