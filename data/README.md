# Stretching molecular hydrogen

This animation from the [GitHub profile](https://github.com/FelixJiashengFu) follows a sequence of 94 fixed-nuclei electronic structure calculations. Each frame uses one computed geometry. The playback speed has no physical meaning.

[Energy table](h2-energies.csv) · [Axial densities](h2-density.csv) · [Versions and atomic references](h2-run.json) · [Calculation script](../scripts/compute-h2.py) · [Timeline sources](milestones.md)

<p><picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/h2-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../assets/h2-light.svg">
  <img alt="Singlet H₂ scan with the FCI density on the bond axis. At 5 Å restricted PBE and PBE0 remain above the energy of two separated H atoms while FCI is within 0.006 millihartree of its atomic reference." src="../assets/h2-light.svg" width="100%">
</picture></p>

## Reading the curves

For each method $M$, the energy shown is

$$\Delta E_M(R)=E_M(\mathrm{H}_2;R)-2E_M(\mathrm{H}).$$

Each zero uses that method’s own isolated hydrogen doublet energy. The molecular energy includes nuclear repulsion. The CSV stores hartree. The figure shows millihartree (mEh), with 1 mEh equal to 0.001 hartree.

| H–H separation (Å) | Singlet FCI (mEh) | Restricted PBE (mEh) | Restricted PBE0 (mEh) |
| ---: | ---: | ---: | ---: |
| 0.74 | −172.712 | −166.833 | −166.386 |
| 2.50 | −5.060 | +38.426 | +57.911 |
| 5.00 | −0.006 | +81.124 | +116.343 |

At large separations, the spin-restricted singlet maintains equal spin populations on each atom. At dissociation, the exact functional must give an isolated H atom the same energy for an equal mixture of its two degenerate spin states as for either pure state. The positive offsets here illustrate the static correlation error associated with violating that condition. The comparison follows the idea in [Cohen, Mori-Sánchez and Yang, Fig. 1](https://arxiv.org/abs/0805.1724). All numbers on this page come from the linked calculations.

Five angstrom is a finite separation. Broken-symmetry unrestricted calculations can give different curves. Full configuration interaction (FCI) solves the two-electron problem within the chosen orbital basis to numerical tolerance. Residual basis error remains. These values describe a nonrelativistic Born–Oppenheimer scan and exclude vibration, thermal corrections and counterpoise corrections. They should not be interpreted as measured dissociation energies.

## What was calculated

- **Geometry.** A neutral singlet with protons at $z=\pm R/2$. The grid runs from 0.40 to 5.00 Å in steps of 0.05 Å with one extra point at 0.74 Å. The connected segments guide the eye. The animation pauses briefly near equilibrium and at the ends, then retraces the same geometries.
- **Basis.** [Dunning cc-pVTZ](https://doi.org/10.1063/1.456153) with spherical functions, 14 per H, 28 for H₂. Isolated atoms use one atomic basis centre each.
- **Density functionals.** [PBE](https://doi.org/10.1103/PhysRevLett.77.3865) and [PBE0](https://doi.org/10.1063/1.478522) with spin-restricted molecular orbitals and unrestricted, spin-polarized atomic references. PySCF grid level 4, molecular D₂h symmetry, SCF energy tolerance 10⁻¹¹ hartree. All SCF calculations converged.
- **Wavefunction reference.** [PySCF singlet FCI](https://pyscf.org/pyscf_api_docs/pyscf.fci.html) uses all 28 spatial orbitals from restricted Hartree–Fock, two active electrons, no frozen orbitals and a solver tolerance of 10⁻¹². The isolated one-electron energy comes from diagonalizing the atomic Hamiltonian in the same basis family.
- **Density plot.** The right panel shows the spin-summed FCI density $\rho(0,0,z)$ in electrons per bohr³. It is a line through the three-dimensional density. The CSV tabulates 129 positions on the positive half-axis, including zero, out to 3.2 Å at 0.025 Å intervals. The negative side uses inversion symmetry, checked at all 94 geometries. Gold diamonds mark the nuclei. The density is calculated from the FCI one-particle density matrix. Its trace in the orthonormal orbital basis equals two.

## Numerical checks

At every geometry, the script also diagonalizes the full 784-dimensional matrix for one spin-up and one spin-down electron with SciPy. This second solver shares the same molecular integrals. The largest difference from PySCF singlet FCI was 9.77 × 10⁻¹⁴ hartree in energy and 9.845 × 10⁻⁸ in any element of the spin-summed one-particle density matrix. These checks test the solvers within the basis.

For a separate grid check, the PBE and PBE0 scans were repeated at 0.74, 2.50 and 5.00 Å with grid level 6 and molecular symmetry disabled. The atomic references were recomputed on the same denser grid. The largest absolute change in relative energy was 1.604 × 10⁻⁷ hartree. These three spot checks do not bound the error at other geometries.

## Reproduce the calculations

Run from the repository root in an isolated Python environment. The original run used Python 3.13.9 and Libxc 7.0.0. The [run record](h2-run.json) includes the other versions, unit conversion, atomic energies and solver checks. Numerical libraries can change the last digits.

```sh
python -m pip install pyscf==2.13.0 numpy==2.3.5 scipy==1.16.3
python scripts/compute-h2.py
```

The calculation writes both CSV files and the run record after all geometries pass. The optional grid check can be repeated in a separate copy by setting `GRID = 6`, `R_VALUES = [0.74, 2.50, 5.00]` and `symmetry=False` in the calculation script. Compare each relative energy with the corresponding row in the original CSV.

To redraw the profile, use the original 94-point files and run `python3 scripts/build-artwork.py` with the fonts and tools listed in [MAINTENANCE.md](../MAINTENANCE.md). The routine GitHub refresh leaves the scientific data and figures unchanged.
