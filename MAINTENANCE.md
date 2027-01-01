# 个人主页：维护说明

主页目标：`https://github.com/FelixJiashengFu`。本目录对应公开同名仓库 `FelixJiashengFu/FelixJiashengFu` 的 `main` 分支，根目录的 `README.md` 显示在个人主页。主页上的文字全部为英文。

## 页面组成

- **横幅** `assets/header-*.svg` 保留 Snell Roundhand Bold 签名和三栏公式，点击进入 [E<sub>xc</sub> Atlas](https://felixjiashengfu.github.io/exc-functional-history/?lang=en)。三栏依次展示 Kohn–Sham 的能量分解、PBE 交换增强因子的小梯度展开和氢原子的分数电荷条件。
- **项目目录** [Explore projects](https://felixjiashengfu.github.io/FelixJiashengFu/) 由 GitHub Pages 发布 main 分支的 `/docs`。首页横幅下方的 `assets/projects-*.svg` 链接到目录，四个分类链接通过 `?topic=` 预选项目。这条横幅与顶部横幅共用双细线、颗粒、菱形和字体，配色反过来，以金色为底、墨绿为字，亮暗两套颜色在 `scripts/project_banner.py` 的 `THEMES`。目录页沿用同一套配色，颜色变量集中在 `docs/directory.css` 开头。
- **横幅背景的颗粒**：`scripts/grain.png` 是从颗粒照片里裁出来的一条 1 位 PNG（1500 像素宽，阈值 90），以 base64 内嵌在横幅 SVG 里当蒙版用，深色版染成米白、浅色版染成墨绿，到公式一带渐隐。顶部小字和标语底下垫了一圈底色描边，避免被颗粒压住。项目横幅和目录页也用这张图，目录页读取的是副本 `docs/grain.png`。要换图，替换这两个文件后重新运行 `build-artwork.py`。
- **发展时间轴** `assets/timeline-*.svg` 按行从左到右读。改动 `MILESTONES` 时同步更新 [各节点的论文及日期](data/milestones.md)。Skala 使用预印本版本日期。
- **雅各布天梯** `assets/ladder-*.svg` 从下到上按泛函使用的信息分类。示例与公式分别见 `RUNGS` 和 `EQUATIONS`。层级不能直接用来比较不同体系上的精度。
- **三张章节卡** `assets/pipeline-{ks,pbe,dm21}-*.svg` 分别链接到图谱的 `#ks`、`#pbe`、`#ml-dm21`。每张卡保留原来的标题、作者、横向步骤、公式和底部链接。
- **单电子动画** `assets/foundations-*.svg` 对比 H、He⁺、Li²⁺。上图画径向概率密度，下图画从原点逐渐累加的 Hartree 能和局域自旋密度近似下交换能的绝对值。各图横轴都是 0 至 6 bohr，圆点同步标记同一半径。点击进入氢原子实验。
- **氢分子解离动画** `assets/h2-*.svg` 从 [计算记录和 CSV](data/README.md) 读取 94 个固定核构型。能量、核位置与键轴密度逐帧同步。开启减少动态效果时显示 2.50 Å 的静态截面。日常重绘不用重新运行 PySCF。更改基组或方法时，请重算原子和分子、重新核查数值，并同步修改方法说明和图片替代文本。
- **贡献统计** `assets/ledger-*.svg`、**最近推送的四个仓库** `assets/focus-*.svg`、**贡献贪吃蛇** `assets/snake-*.svg`：由工作流每两小时重画一次（每个偶数小时的 17 分，UTC）。公开仓库用标准 GitHub 托管运行器是免费且不限量的，每次运行约 12 秒；GitHub 的定时任务是尽力而为，实际开始时间可能晚很多。数据没有变化时不产生提交。刷新提交以 `github-actions[bot]` 的身份提交，不计入个人贡献数：如果用本人身份提交，每次刷新都会让贡献数加一，下一次刷新又因此重画，形成自我循环。
- 深色和浅色各一套 SVG。文字和公式都已转为路径，不依赖访客电脑上的字体。

## 文字的写法

主页沿用第一人称写兴趣、启发和期待。每张卡注明所述工作的作者。图谱及论文链接供读者继续阅读。

## 公式与数据出处

除 H₂ 扫描图标注的长度和能量单位外，公式采用原子单位。章节和实验可对照 [图谱源码](https://github.com/FelixJiashengFu/exc-functional-history) 中的 `content/en.js`、`content/shared.js` 与 `assets/models.js`。

| 图卡 | 核对要点 | 文献 |
| --- | --- | --- |
| Kohn–Sham | 占据自旋轨道给出密度，交换关联能包含动能差 | [Kohn 与 Sham，1965](https://doi.org/10.1103/PhysRev.140.A1133) |
| PBE | 非自旋极化交换，κ = 0.804，μ 分别取约 0.21951 与 10/81 | [PBE，1996](https://doi.org/10.1103/PhysRevLett.77.3865) 和 [PBEsol，2008](https://arxiv.org/abs/0711.0156) |
| DM21 | 固定质子，两个自旋占据数之和在 0 和 1 之间。平面给出精确总能量，仅用来说明训练目标 | [平面条件](https://arxiv.org/abs/0809.5108) 和 [DM21](https://doi.org/10.1126/science.abj6511) |
| 单电子图 | 精确 1s 密度上只考察交换，排除近似相关能和密度弛豫 | [完整积分](https://felixjiashengfu.github.io/exc-functional-history/?lang=en#hydrogen) |
| 后续方向 | 从局域梯度到学习非局域信息 | [Skala 预印本](https://arxiv.org/abs/2506.14665) |

`atom_curves` 用 Simpson 法积分。令 Q(r) 为球内电子数，P(r) 为径向概率密度。按两个半径中的较大者累计 Hartree 积分，被积函数为 P(r)Q(r)/r。交换能绝对值的被积函数为 ¾(6/π)^(1/3) P(r)ρ(r)^(1/3)。图中数字采用积分到无穷远的解析值，Hartree 能为 5Z/16，交换残差约为 0.0445Z。拖动实验中的核电荷可复核这些数值。

## 更新内容

`scripts/build-artwork.py` 生成横幅、时间轴、章节卡、天梯、单电子图、H₂ 动画和 README。修改 `PIPELINES`、`EQUATIONS` 或正文后，从仓库根目录运行 `python3 scripts/build-artwork.py`。

- 需要 Python `fonttools` 和 macOS 自带的 Georgia、Georgia Italic、Arial、Snell Roundhand 字体（在别的电脑上，把这四个字体文件放进同一个文件夹，用环境变量 `FONT_DIR` 指过去）。
- 公式由 LaTeX 排版后转成路径，结果缓存在 `scripts/math/`。只有新增或修改公式时才需要本机装有 `latex`、`dvisvgm` 和 newpx 字体（TeX Live 自带）；不改公式时直接用缓存。
- README 由该脚本整体重写，`<!-- focus:start -->` 与 `<!-- focus:end -->` 之间的内容会原样保留。

`scripts/update-focus.py` 随工作流每两小时重画“Recently pushed”的四张卡：取最近推送的公开仓库，跳过主页仓库、fork、已归档和空仓库，跳过已由主图展示的 exc-functional-history，也跳过简介里没有英文部分的仓库；中英双语的简介只保留英文部分。`scripts/update-stats.py` 重画贡献统计卡。这两个脚本只用 Python 标准库。

修改贪吃蛇颜色：编辑 `.github/workflows/refresh-profile.yml` 的 `color_snake` 和五个 `color_dots` 值。

工作流只使用 GitHub 自动提供的 `GITHUB_TOKEN`，无需添加个人密钥。它需要该仓库的 `contents: write` 权限来保存 `assets/` 中的新 SVG；没有发布包、修改其他仓库或发送消息的步骤。如果更新失败，在仓库的 Actions 页查看 `Refresh profile artwork` 的日志；现有图片仍会保留，修复后可用 Run workflow 重新生成。

## 维护项目目录

[Sync project directory](https://github.com/FelixJiashengFu/FelixJiashengFu/actions/workflows/sync-directory.yml) 每两小时在 UTC 偶数小时的第 47 分钟运行。GitHub 可能延迟调度。在 Actions 里选择 Run workflow 可立即同步。此工作流和主页图卡刷新共用并发组，避免同时写入 README。

- `scripts/project_source.py` 分页读取账号的公开仓库，核对所有者、可见性与公开仓库总数。固定排除名单同时按仓库 ID 和不区分大小写的名称生效，最近推送的卡片也遵守同一规则。清单缺页、重复或请求失败时保留已发布版本。
- `scripts/sync_directory.py` 每次根据当前清单重建目录。新增项目按创建时间从新到旧排列，原有项目按 `data/project-overrides.json` 的顺序排列。仓库改名后链接随之更新，转私有、删除或转出后在下次成功同步时移除。已公开过的内容可能仍在历史提交或缓存中。
- `data/project-overrides.json` 以稳定的仓库 ID 保存人工分类、双语简介和图标。它只为通过公开性筛选的项目提供展示信息。`style` 字段依次为底色、强调色、圆角和图标序号，目录页的按钮统一为金色，目前只读取其中的图标序号。网站链接取 GitHub Pages 地址，自定义域名可在 `site` 字段指定。
- 新项目默认使用名称、Topics 和中英文简介推断分类。没有可识别线索时归到开发与效率。可在新项目的 GitHub Topics 中加一个标签指定分类。化学与材料用 `directory-chemistry`，开发与效率用 `directory-tools`，数理与学习用 `directory-science`，校园与体验用 `directory-campus`。人工配置优先级最高。
- `scripts/directory.html` 是页面模板，`docs/index.html` 是生成结果。页首签名的轮廓取自 `assets/header-light.svg`，以 `#signature` 符号内嵌在模板里。搜索和语言切换在 `docs/directory.js` 中实现，搜索词仅在浏览器内使用。亮暗横幅、README 替代文字和统计卡都按实际收录数生成。横幅轮廓模板由 `scripts/build-artwork.py` 生成，日常同步无需字体或第三方依赖。
- 运行 `python3 -m unittest discover -s tests -v` 可离线检查分类、隐私过滤、分页和渲染。运行 `python3 scripts/sync_directory.py` 可在本地同步。工作流仅提交发生变化的页面和图卡，发现 Pages 内容不同后请求重新构建并核对线上 HTML。

## 来源

- [GitHub：个人主页 README 规则](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)
- [Platane/snk：贡献图贪吃蛇](https://github.com/Platane/snk)，动画由该项目生成，未将其源代码复制入本仓库。
- 统计来源：GitHub REST 公共用户资料与 GraphQL `contributionCalendar`。柱高为对应月份贡献数，首尾月份可能不完整；卡片底部标注实际日期范围和刷新日期。
