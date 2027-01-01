<!-- Static artwork is kept in this repository. Contribution artwork is refreshed every two hours by GitHub Actions. -->
<p align="center"><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/header-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/header-light.svg">
  <img alt="Jiasheng Fu. How much can we learn about interacting electrons from their density alone? A history of exchange and correlation in density functional theory, 1927–2026." src="./assets/header-light.svg" width="100%">
</picture></a></p>

<p align="center"><a href="https://felixjiashengfu.github.io/FelixJiashengFu/"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/projects-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/projects-light.svg">
  <img alt="Explore 78 projects. Search the directory by topic and star a project you like on GitHub." src="./assets/projects-light.svg" width="100%">
</picture></a></p>

<p align="center">
  <a href="https://felixjiashengfu.github.io/FelixJiashengFu/?topic=chemistry">Chemistry &amp; materials</a> &nbsp;·&nbsp;
  <a href="https://felixjiashengfu.github.io/FelixJiashengFu/?topic=tools">Developer tools</a> &nbsp;·&nbsp;
  <a href="https://felixjiashengfu.github.io/FelixJiashengFu/?topic=science">Math &amp; science</a> &nbsp;·&nbsp;
  <a href="https://felixjiashengfu.github.io/FelixJiashengFu/?topic=campus">Campus &amp; play</a>
</p>

## The history of the exchange–correlation functional

<sub>Explore the <a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en">E<sub>xc</sub> Atlas</a> (1927–2026) in six languages. Open the timeline for the papers or choose one of the three chapters below. · <a href="https://github.com/FelixJiashengFu/exc-functional-history">GitHub ↗</a></sub>

<p><a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/data/milestones.md"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/timeline-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/timeline-light.svg">
  <img alt="Selected milestones in density functional theory. 1927 · Thomas–Fermi. Kinetic energy from density. 1930 · Dirac. Local exchange. 1964 · Hohenberg–Kohn. The ground-state density. 1965 · Kohn–Sham. An auxiliary orbital system. 1980 · Ceperley &amp; Alder. Monte Carlo for the electron gas. 1988 · B88 &amp; LYP. Exchange and correlation models. 1993–94 · B3LYP. A three-parameter hybrid with LYP. 1996 · PBE. A GGA built from constraints. 1999 · PBE0. One quarter exact exchange. 2001 · Jacob’s ladder. Five levels of information. 2006 · B2PLYP. A perturbative correlation term. 2006 · HSE06. Screening the exchange interaction. 2015 · SCAN. A constrained meta-GGA. 2020 · r²SCAN. Regularization for numerical stability. 2021 · DM21. Learning from fractional electrons. 2025–26 · Skala. Learned nonlocality · preprint." src="./assets/timeline-light.svg" width="100%">
</picture></a></p>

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

## Jacob’s ladder

<sub>Read from the bottom up. The five rungs group approximations by their ingredients. Machine learning can enter at several levels. · <a href="https://doi.org/10.1063/1.1390175">Perdew &amp; Schmidt (2001)</a></sub>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en#ladder"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/ladder-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/ladder-light.svg">
  <img alt="Jacob’s ladder groups approximations by the information they use. 1. Local density. Density at a point. LDA · PW92 correlation. 2. GGA. How rapidly the density varies. PBE  ·  PBEsol. 3. Meta-GGA. Orbital kinetic energy density. SCAN  ·  r²SCAN. 4. Hybrid. Exact exchange from occupied orbitals. B3LYP  ·  PBE0  ·  HSE06. 5. Double hybrid or RPA. Virtual orbitals in the correlation energy. B2PLYP  ·  RPA." src="./assets/ladder-light.svg" width="100%">
</picture></a></p>

## Why does a single electron repel itself?

<sub>Hydrogen has no electron pair. Yet its density appears twice in the Hartree integral. The gap between the two plateaus in each lower plot shows how much self-interaction remains with exchange in the local spin-density approximation (LSDA).</sub>

<p><a href="https://felixjiashengfu.github.io/exc-functional-history/?lang=en&amp;view=lab&amp;lab=atom&amp;p=1#hydrogen"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/foundations-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/foundations-light.svg">
  <img alt="Hydrogen, helium ion and doubly ionized lithium each have one electron. The radial probability peaks at 1/Z bohr. Exact exchange cancels the entire Hartree energy, 5Z/16 hartree. Local spin-density exchange on the exact density leaves about 0.0445 Z hartree. The lower curves accumulate Hartree energy and the magnitude of local exchange from the nucleus outwards." src="./assets/foundations-light.svg" width="100%">
</picture></a></p>

## What happens when H₂ comes apart?

At each bond length, the left panel compares the energy of H₂ with two isolated hydrogen atoms. The right panel shows the electron density along the bond. Full configuration interaction (FCI) gives a reference within the cc-pVTZ basis used throughout.

<p><a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/data/README.md"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/h2-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/h2-light.svg">
  <img alt="Spin-restricted molecular hydrogen in cc-pVTZ at 94 geometries. Energy is measured from two isolated, spin-polarized H atoms for each method. At 5 angstrom the differences in millihartree are +81.124 for PBE, +116.343 for PBE0 and −0.006 for singlet full CI. The other panel shows the full CI electron density on the bond axis, with the two protons marked. Open the figure for data." src="./assets/h2-light.svg" width="100%">
</picture></a></p>

At 5 Å, the FCI curve is close to zero. The spin-restricted PBE and PBE0 curves remain above it. The [fractional-spin condition](https://felixjiashengfu.github.io/exc-functional-history/?lang=en#frac) explains why this matters. A separated atom can have one electron on average and still have the wrong energy.

<sub>94 calculated geometries · <a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/data/README.md">Methods and checks</a> · <a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/data/h2-energies.csv">Energies</a> · <a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/data/h2-density.csv">Density profiles</a> · <a href="https://github.com/FelixJiashengFu/FelixJiashengFu/blob/main/scripts/compute-h2.py">Reproduce the scan</a></sub>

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
  <img alt="Contributions over the past year, projects in the directory, and monthly activity. Refreshed every two hours." src="./assets/ledger-light.svg" width="100%">
</picture>

## Recently pushed

<table>
<!-- focus:start -->
<tr>
<td width="50%"><a href="https://github.com/FelixJiashengFu/particle-rust-dance"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-1-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-1-light.svg">
  <img alt="particle-rust-dance: Particle/Dance · GPU force-field &amp; molecular dynamics simulator in Rust (wgpu + egui) | Rust GPU" src="./assets/focus-1-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/open-bio-index"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-2-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-2-light.svg">
  <img alt="open-bio-index: OpenBioIndex — a weekly-updated, searchable atlas of 87,468 open-source biology, bioinformatics, drug discovery &amp; computational chemistry tools across GitHub, bio.tools, BioContainers, Bioconductor, Zenodo, Hugging Face &amp; more. 15 domains, 12 platforms, bilingual search &amp; curated Chinese summaries." src="./assets/focus-2-light.svg" width="100%">
</picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/FelixJiashengFu/chem-research-molastria"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-3-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-3-light.svg">
  <img alt="chem-research-molastria: MolAstria · A computational chemistry atlas: 2,600+ resources refreshed weekly, a 25-chapter handbook, 46 journals, 27 science models, a Model API with 15 ML potentials, quantum chemistry in the browser and an AI lab." src="./assets/focus-3-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/open-ai-index"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-4-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-4-light.svg">
  <img alt="open-ai-index: OpenAIIndex: a weekly-updated, multi-platform atlas of open-source AI tools, models and datasets" src="./assets/focus-4-light.svg" width="100%">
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

<p align="center"><a href="https://github.com/FelixJiashengFu/FelixJiashengFu#start-of-content" title="Open the repository and select Star at the top right"><img src=".github/star.svg" width="234" height="36" alt="Star this profile repo · FelixJiashengFu"></a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/snake-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/snake-light.svg">
  <img alt="Animated snake moving through the cells of a year of GitHub contributions." src="./assets/snake-light.svg" width="100%">
</picture>

<p align="center"><sub><a href="https://github.com/FelixJiashengFu?tab=repositories">All repositories ↗</a> &nbsp; · &nbsp; Contribution animation by <a href="https://github.com/Platane/snk">Platane/snk</a></sub></p>
