<!-- Static artwork is kept in this repository. Contribution artwork is refreshed every two hours by GitHub Actions. -->
<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/header-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/header-light.svg">
  <img alt="Jiasheng Fu. Curious about what statistical mechanics, differential equations and neural models can teach one another." src="./assets/header-light.svg" width="100%">
</picture></p>

## Three ideas I keep returning to

<sub>Each card follows one model from input to output, with its equations at the centre. The models belong to their authors, who are named on each card.</sub>

<p><a href="https://github.com/FelixJiashengFu/zao-workbench"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-zao-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-zao-light.svg">
  <img alt="zao-workbench: SMILES, ten conformers, 3D EGNN and 2D GIN, 64-query pooling, RBF Transformer, Boltzmann weights, ensemble Transformer, SVM and LightGBM. Equations: Boltzmann conformer weights and cosine similarity of embeddings." src="./assets/pipeline-zao-light.svg" width="100%">
</picture></a></p>

<p><a href="https://github.com/FelixJiashengFu/EGMOF"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-egmof-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-egmof-light.svg">
  <img alt="EGMOF and egmof-rs: target property, Prop2Desc diffusion, 183-d descriptor, Desc2MOF Transformer, MOF2Desc validator, SELFIES linkers, PORMAKE assembly, ZAO screening. Equations: forward diffusion, reverse step, revised autocorrelations, weighted MSE." src="./assets/pipeline-egmof-light.svg" width="100%">
</picture></a></p>

<p><a href="https://github.com/FelixJiashengFu/sno-rs"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-sno-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-sno-light.svg">
  <img alt="sno-rs: Hamiltonian PDE, Rust dataset engine, SymplecticFNO1d, verification, spectral folding, Rust rollout. Equations: shear block update, symplecticity condition, exact spectral folding." src="./assets/pipeline-sno-light.svg" width="100%">
</picture></a></p>

## Two mechanics underneath

<sub>Quantum mechanics above, classical mechanics below, the three models between. Each line names something the model really borrows.</sub>

<p><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/foundations-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/foundations-light.svg">
  <img alt="Quantum mechanics above, drawn as three Gaussian wave packets with the Schrödinger equation; classical mechanics below, drawn as the phase portrait of a pendulum with Hamilton’s equations; the three models between. ZAO: from quantum mechanics, MMFF94, the force field behind every conformer energy, was fitted to ab initio calculations. From classical mechanics, Each conformer is relaxed on a classical energy surface; that energy filters and weights it. EGMOF: from quantum mechanics, New linkers are relaxed with GFN2-xTB; the band-gap targets come from DFT (QMOF). From classical mechanics, Hydrogen-uptake labels come from classical grand-canonical Monte Carlo (RASPA). SNO: from quantum mechanics, The Schrödinger equation is one of its PDEs: Re ψ and Im ψ take the roles of q and p. From classical mechanics, Hamilton’s equations and the symplectic form; Verlet and Yoshida integrators make the data." src="./assets/foundations-light.svg" width="100%">
</picture></p>

## What could come next

One current line of world-model research, from Yann LeCun and collaborators, rests on a single idea: predict the representation, not the pixels. [V-JEPA 2](https://arxiv.org/abs/2506.09985) learns from video and plans robot actions in that latent space. [LeJEPA](https://arxiv.org/abs/2511.08544) argues that the embeddings should follow an isotropic Gaussian, [LeWorldModel](https://arxiv.org/abs/2603.19312) trains such a model end to end from pixels with two loss terms, and a [later paper](https://arxiv.org/abs/2605.26379) gives conditions under which the representation provably recovers the latent variables of the world.

Each of the three ideas above has a place in that picture, and some of the joining has already begun:

- **A predictor that keeps the symplectic form.** [LeHami](https://arxiv.org/abs/2610.15267) replaces the JEPA predictor with a Hamiltonian flow and a leapfrog step, tested on pendulums, a two-body system and a cart pole. SNO builds the same guarantee into an operator for PDEs. A latent world model for fields, with a structure-preserving operator as its predictor, is the combination I would most like to try.
- **Molecules as an ensemble, predicted in latent space.** [Mol-JEPA](https://arxiv.org/abs/2608.22642) and [Atom-JEPA](https://arxiv.org/abs/2610.08400) bring latent prediction to molecules and crystals; their abstracts speak of structures, not of conformer ensembles or of motion. A model that predicts, in representation space, how a Boltzmann-weighted ensemble shifts is something I would like to see.
- **Design as planning.** EGMOF diffuses toward a target property in descriptor space; a world model plans toward a goal in latent space. Both search an abstract space instead of atom positions, and I would like to know how far one can do the other's job.
- **Gaussian latents on both sides.** A diffusion model ends in Gaussian noise, and LeJEPA asks for Gaussian embeddings. Whether that is coincidence or a shared reason is something I would like to understand.

<sub>Papers as cited on arXiv in December 2026.</sub>

## What I hope to see

These ideas were developed apart, and I think they belong together. The forward process of a diffusion model is, in its continuous limit, a stochastic differential equation; its density follows a Fokker–Planck equation, and that is the same mathematics statistical mechanics uses for relaxation toward equilibrium. A map that preserves symplectic structure is what molecular dynamics has relied on for decades to stay stable over long runs.

I expect models that draw on all of this at once to do things none of them does alone, in ways that are hard to predict from here. Molecules and materials are where I would most like to see it tried, and I would like to help find out what happens.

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
<td width="50%"><a href="https://github.com/FelixJiashengFu/paper-orchestra-studio"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-1-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-1-light.svg">
  <img alt="paper-orchestra-studio: Local AI-native scientific writing &amp; LaTeX workbench: multi-agent PaperOrchestra pipeline, Tauri desktop app with SyncTeX editor, 19 venue templates, submission audits, Zotero/Overleaf sync. Ships as plugins for Claude Code, Antigravity, Codex, Qoder &amp; WorkBuddy (24 MCP tools, 12 skills)." src="./assets/focus-1-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/professor-voznyy-research"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-2-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-2-light.svg">
  <img alt="professor-voznyy-research: Bilingual (/EN) research atlas of Prof. Oleksandr (Alex) Voznyy: publications, chemistry, device physics and math" src="./assets/focus-2-light.svg" width="100%">
</picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/FelixJiashengFu/chem-research-molastria"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-3-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-3-light.svg">
  <img alt="chem-research-molastria: MolAstria · A computational chemistry atlas: 2,600+ resources refreshed weekly, a 25-chapter handbook, 46 journals, 27 science models, a Model API with 15 ML potentials, quantum chemistry in the browser and an AI lab." src="./assets/focus-3-light.svg" width="100%">
</picture></a></td>
<td width="50%"><a href="https://github.com/FelixJiashengFu/pde-visualization"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/focus-4-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/focus-4-light.svg">
  <img alt="pde-visualization: Interactive PDE visualization library: categorized, offline-ready lessons with simulations, proofs, and numerical verification." src="./assets/focus-4-light.svg" width="100%">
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
