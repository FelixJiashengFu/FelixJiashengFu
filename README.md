<!-- Static artwork is kept in this repository. Contribution artwork is refreshed every two hours by GitHub Actions. -->
<p align="center"><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/header-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/header-light.svg">
  <img alt="Jiasheng Fu. How much can we learn about interacting electrons from their density alone? A history of exchange and correlation in density functional theory, 1927–2026." src="./assets/header-light.svg" width="100%">
</picture></a></p>

## The history of the exchange–correlation functional

<sub>Explore the <a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en">E<sub>xc</sub> Atlas</a> (1927–2026) in six languages. Each card opens a chapter with equations and original papers. · <a href="https://github.com/FelixJiashengFu/exc-functional-history">GitHub ↗</a></sub>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en#ks"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-ks-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-ks-light.svg">
  <img alt="Kohn and Sham (1965). Occupied auxiliary orbitals reproduce the ground-state density. Subtract their kinetic energy and the classical Hartree term from the universal functional to define the exchange–correlation energy." src="./assets/pipeline-ks-light.svg" width="100%">
</picture></a></p>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en#pbe"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-pbe-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-pbe-light.svg">
  <img alt="PBE (1996) and PBEsol (2008). The reduced gradient measures how rapidly the density varies. Both exchange factors start at one and approach 1.804, but PBEsol rises more slowly near zero." src="./assets/pipeline-pbe-light.svg" width="100%">
</picture></a></p>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en#ml-dm21"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-dm21-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-dm21-light.svg">
  <img alt="DM21 (2021) used fractional charge and spin examples in training. For hydrogen with up to one electron, the exact total energy in hartree is minus half the sum of the two spin occupations. These are targets, not DM21 predictions." src="./assets/pipeline-dm21-light.svg" width="100%">
</picture></a></p>

## Why does a single electron repel itself?

<sub>Hydrogen has no electron pair. Yet its density appears twice in the Hartree integral. The gap between the two plateaus in each lower plot shows how much self-interaction remains with exchange in the local spin-density approximation (LSDA).</sub>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en&amp;view=lab&amp;lab=atom&amp;p=1#hydrogen"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/foundations-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/foundations-light.svg">
  <img alt="Hydrogen, helium ion and doubly ionized lithium each have one electron. The radial probability peaks at 1/Z bohr. Exact exchange cancels the entire Hartree energy, 5Z/16 hartree. Local spin-density exchange on the exact density leaves about 0.0445 Z hartree. The lower curves accumulate Hartree energy and the magnitude of local exchange from the nucleus outwards." src="./assets/foundations-light.svg" width="100%">
</picture></a></p>

## Three experiments to try

What draws me to density functional theory is how much a simple example can tell us about an approximation. These are three places where a small change in the input makes the physics visible.

- **[Turn up the nuclear charge](https://felixjiashengfu.github.io/exc-functional-history/?lang=en&view=lab&lab=atom&p=1#hydrogen).** Go from hydrogen to He⁺. The most probable radius halves and the exchange error doubles. Both calculations use the exact 1s density, so the difference comes from the exchange approximation alone.
- **[Flatten the density](https://felixjiashengfu.github.io/exc-functional-history/?lang=en&view=lab&lab=enhance&p=1.5#pbe).** Move the reduced gradient to zero. PBE and PBEsol agree there. Move it slightly to the right and watch how the choice of a single coefficient changes the curvature.
- **[Compare two hybrids](https://felixjiashengfu.github.io/exc-functional-history/?lang=en&view=compare&pair=pbe0,hse#hse).** PBE0 and HSE06 both quote 25% exact exchange. Follow two electrons farther apart and the distinction becomes clear. HSE06 limits that fraction to the short-range part of the interaction.

<sub><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en&amp;view=library">Original papers</a> · <a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en&amp;view=index">All topics</a> · <a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en&amp;view=lab">Interactive labs</a> · <a href="https://github.com/FelixJiashengFu/exc-functional-history">exc-functional-history</a></sub>

## What I hope to see

The two points on the PBE card have the same density but different surroundings. [Skala](https://felixjiashengfu.github.io/exc-functional-history/?lang=en#ml-skala) takes this question further. In their [2025 preprint, revised in 2026](https://arxiv.org/abs/2506.14665), Luise and colleagues let a neural network learn which information from farther away matters for exchange and correlation.

I’d like to follow both the [energy and the electron density](https://felixjiashengfu.github.io/exc-functional-history/?lang=en#ml-diff) as a hydrogen molecule comes apart. Can a learned functional recover the energy of two isolated atoms and put one electron on each, even when the calculation treats both spins equally?

## Ledger

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/ledger-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/ledger-light.svg">
  <img alt="Contributions over the past year, public repositories, and monthly activity. Refreshed every two hours." src="./assets/ledger-light.svg" width="100%">
</picture>

## Recently pushed

<table>
<!-- focus:start -->
<tr>
<td width="50%"><a href="https://github.com/FelixJiashengFu/particle-rust"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-1-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-1-light.svg">
  <img alt="particle-rust: Particle/Dance · GPU force-field &amp; molecular dynamics simulator in Rust (wgpu + egui) | Rust GPU" src="./assets/focus-1-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/paper-explain"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-2-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-2-light.svg">
  <img alt="paper-explain: Interactive Paper Explainer Collection with WebGL2 Liquid Glass UI" src="./assets/focus-2-light.svg" width="100%">
</picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/FelixJiashengFu/open-phys-index"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-3-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-3-light.svg">
  <img alt="open-phys-index: A searchable, bilingual atlas of 92k+ open-source physics tools across GitHub, CERN/LIGO GitLab, HepForge, ASCL, swMATH, PyPI/conda, Zenodo and more — synced weekly." src="./assets/focus-3-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/chem-research-molastria"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-4-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-4-light.svg">
  <img alt="chem-research-molastria: MolAstria · A computational chemistry atlas: 2,600+ resources refreshed weekly, a 25-chapter handbook, 46 journals, 27 science models, a Model API with 15 ML potentials, quantum chemistry in the browser and an AI lab." src="./assets/focus-4-light.svg" width="100%">
</picture></a></td>
</tr>
<!-- focus:end -->
</table>

## Elsewhere

<p align="center">
  <a href="https://github.com/FelixJiashengFu/chem-rs">chem-rs</a> ·
  <a href="https://github.com/FelixJiashengFu/NMR-READ">NMR-READ</a> ·
  <a href="https://github.com/FelixJiashengFu/decoupled-gtl">decoupled-gtl</a> ·
  <a href="https://github.com/FelixJiashengFu/dwsim2idaes">dwsim2idaes</a> ·
  <a href="https://github.com/FelixJiashengFu/open-chem-index">open-chem-index</a> ·
  <a href="https://molastria.com/">MolAstria</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/snake-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/snake-light.svg">
  <img alt="Animated snake moving through the cells of a year of GitHub contributions." src="./assets/snake-light.svg" width="100%">
</picture>

<p align="center"><sub><a href="https://github.com/FelixJiashengFu?tab=repositories">All repositories ↗</a> &nbsp; · &nbsp; Contribution animation by <a href="https://github.com/Platane/snk">Platane/snk</a></sub></p>
