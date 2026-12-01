# 个人主页：维护说明

主页目标：`https://github.com/FelixJiashengFu`。本目录对应公开同名仓库 `FelixJiashengFu/FelixJiashengFu` 的 `main` 分支，根目录的 `README.md` 显示在个人主页。主页上的文字全部为英文。

## 页面组成

- **横幅** `assets/header-*.svg`：花体（Snell Roundhand Bold）的姓名，下面三条公式各代表一条流水线：ZAO 的玻尔兹曼构象权重、EGMOF 的前向扩散、SNO 的保辛条件。
- **横幅背景的颗粒**：`scripts/grain.png` 是从颗粒照片里裁出来的一条 1 位 PNG（1500 像素宽，阈值 90），以 base64 内嵌在横幅 SVG 里当蒙版用，深色版染成米白、浅色版染成墨绿，到公式一带渐隐。顶部小字和标语底下垫了一圈底色描边，避免被颗粒压住。要换图，替换这个文件后重新运行 `build-artwork.py`。
- **三张流水线卡** `assets/pipeline-{zao,egmof,sno}-*.svg`：每张卡自上而下是仓库名与出处说明、按顺序排开的流水线各阶段（阶段名、方法、张量形状或实测数字）、该仓库的核心公式、技术栈。没有插图，全部是文字与公式（横幅背景的颗粒纹理是唯一的位图）。
- **两种力学的图** `assets/foundations-*.svg`：上面是量子力学（三个高斯波包，载波在固定包络下移动），下面是经典力学（单摆的相图，三个势阱各对着一个模型，金色相点沿轨道运动），中间写每个模型从两边各借了什么。两幅图都是按公式算出来画的，动画用 SVG 自带的 SMIL。每句话的出处：ZAO 的 MMFF94 来自力场原始文献与模型卡；EGMOF 的 GFN2-xTB、QMOF（DFT）和 RASPA GCMC 来自其 README；SNO 的薛定谔方程拆成 (Re ψ, Im ψ) 以及 Verlet / Yoshida 积分器来自 `crates/sno-core/src/pde.rs`。
- **贡献统计** `assets/ledger-*.svg`、**最近推送的四个仓库** `assets/focus-*.svg`、**贡献贪吃蛇** `assets/snake-*.svg`：由工作流每两小时重画一次（每个偶数小时的 17 分，UTC）。公开仓库用标准 GitHub 托管运行器是免费且不限量的，每次运行约 12 秒；GitHub 的定时任务是尽力而为，实际开始时间可能晚很多。数据没有变化时不产生提交。刷新提交以 `github-actions[bot]` 的身份提交，不计入个人贡献数：如果用本人身份提交，每次刷新都会让贡献数加一，下一次刷新又因此重画，形成自我循环。
- 深色和浅色各一套 SVG。文字和公式都已转为路径，不依赖访客电脑上的字体。

## 文字的写法

主页上的文字只写三件事：对什么感兴趣、这三个模型带来的启发、对未来的期望。不写“我做了什么”，不写加速倍数之类的成果数字。三个模型都是别人的工作，每张卡上写明原作者；仓库本身只用中性的说法带过（例如“the fork adds egmof-rs”）。改文字时保持这个口径，并且只写属实的内容。

## “What could come next” 一节

这一节讲世界模型（LeCun 团队的 JEPA 一线）以及它和三张卡可以怎样结合。里面每篇论文都在 2026 年 12 月对照 arXiv 摘要页核实过标题、作者和结论：V-JEPA 2（2506.09985）、LeJEPA（2511.08544）、LeWorldModel（2603.19312）、When Does LeJEPA Learn a World Model?（2605.26379）、LeHami（2610.15267）、Mol-JEPA（2608.22642）、Atom-JEPA（2610.08400）。这个方向变化很快，过一段时间需要重新核对；“我想试”“我想看到”这些话是期望，不是已经做了的事。

## 公式出处

公式只取自对应仓库，改动时请回到出处核对：

| 卡片 | 公式 | 出处 |
| :--- | :--- | :--- |
| zao-workbench | 玻尔兹曼构象权重（10 个构象，MMFF94 能量，T = 1）。**只有本仓库的架构说明这一处出处**，ZAO 公开的模型卡没有写聚合方式，改动前请对照 `zao` 包源码 | `docs/architecture/zao_architecture_2d.html` |
| zao-workbench | 2,048 维表征的余弦相似度 | `app/server.py` 的 `compute_cosine_matrix` |
| EGMOF | 前向扩散、带条件的反向采样一步 | README 4.1 节（Prop2Desc） |
| EGMOF | RAC 与 D-RAC | README 3.1 节 |
| EGMOF | WMSE | README 4.3 节（MOF2Desc） |
| sno-rs | 剪切块更新 | `python/sno_rs/models/sno.py` 的 `forward` |
| sno-rs | 保辛条件 | `python/sno_rs/verify.py` 的 `check_symplecticity` |
| sno-rs | 精确谱折叠（乘积顺序按 `crates/sno-core/src/safno.rs`：第 0 层先作用） | README「Why Exact Spectral Folding Is Exact」 |

卡片上的数字（参数量、张量形状、加速倍数）同样抄自这些仓库的 README，仓库更新后需要手动同步。EGMOF 是 fork，卡片上写明了原作者与论文，以及本人新增的部分（`egmof-rs`）。

## 更新内容

`scripts/build-artwork.py` 是横幅、流水线卡和 README 的生成源码：流水线的阶段、公式和技术栈都在文件里的 `PIPELINES` 与 `EQUATIONS` 两个表中，改完运行一次即可。

- 需要 Python `fonttools` 和 macOS 自带的 Georgia、Georgia Italic、Arial、Snell Roundhand 字体（在别的电脑上，把这四个字体文件放进同一个文件夹，用环境变量 `FONT_DIR` 指过去）。
- 公式由 LaTeX 排版后转成路径，结果缓存在 `scripts/math/`。只有新增或修改公式时才需要本机装有 `latex`、`dvisvgm` 和 newpx 字体（TeX Live 自带）；不改公式时直接用缓存。
- README 由该脚本整体重写，`<!-- focus:start -->` 与 `<!-- focus:end -->` 之间的内容会原样保留。

`scripts/update-focus.py` 每天重画“Recently pushed”的四张卡：取最近推送的公开仓库，跳过主页仓库、fork、已归档和空仓库，跳过已有流水线卡的仓库，也跳过简介里没有英文部分的仓库；中英双语的简介只保留英文部分。`scripts/update-stats.py` 重画贡献统计卡。这两个脚本只用 Python 标准库。

修改贪吃蛇颜色：编辑 `.github/workflows/refresh-profile.yml` 的 `color_snake` 和五个 `color_dots` 值。

工作流只使用 GitHub 自动提供的 `GITHUB_TOKEN`，无需添加个人密钥。它需要该仓库的 `contents: write` 权限来保存 `assets/` 中的新 SVG；没有发布包、修改其他仓库或发送消息的步骤。如果更新失败，在仓库的 Actions 页查看 `Refresh profile artwork` 的日志；现有图片仍会保留，修复后可用 Run workflow 重新生成。

## 来源

- [GitHub：个人主页 README 规则](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)
- [Platane/snk：贡献图贪吃蛇](https://github.com/Platane/snk)，动画由该项目生成，未将其源代码复制入本仓库。
- 统计来源：GitHub REST 公共用户资料与 GraphQL `contributionCalendar`。柱高为对应月份贡献数，首尾月份可能不完整；卡片底部标注实际日期范围和刷新日期。
