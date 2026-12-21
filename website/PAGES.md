# MindLit 心理健康大模型论文库

网站采用 Vue 3 与 Vite，在浏览器中完成检索。构建生成的 `dist/index.html` 可以直接打开。浏览器本地保存收藏，离线副本不会自动更新。

页面顶部可切换中文和英文。将网址末尾加上 `?lang=zh` 或 `?lang=en` 可以指定分享链接的语言。两种语言共用同一套论文和收藏，主题标签支持中英文检索，论文标题和摘要保持原文。

网站源码、论文元数据和脚本位于 `website/`。项目根目录的 `README.md` 是人工维护的论文清单。GitHub Actions 工作流位于 `.github/workflows/pages.yml`。

## 在 GitHub 首次上线

1. 在 [仓库 Pages 设置](https://github.com/Emo-gml/Awesome-Mental-Health-LLMs/settings/pages) 选择 **Build and deployment → Source → GitHub Actions**。检查仓库允许 Actions 运行，并允许这个工作流写入 gh-pages。
2. 如果使用已准备好 main 和 gh-pages 两个分支的本地仓库，在有写权限的 Git 环境运行 `git push --atomic origin main gh-pages`。命令不强制覆盖远端。若使用源码包，请保留 website 目录结构和隐藏目录 .github，工作流会在第一次运行时创建 gh-pages。受保护的 main 可通过拉取请求合并。
3. 在 [Actions](https://github.com/Emo-gml/Awesome-Mental-Health-LLMs/actions) 检查 **MindLit daily library** 的 build 和 deploy。首次发布使用已有快照。手动点击 Run workflow 可立即检索新论文。上线后的默认地址为 https://emo-gml.github.io/Awesome-Mental-Health-LLMs/ 。

## 投稿与审核

- 网站的「提交论文」会预填公开 GitHub Issue。投稿人需登录 GitHub 并点击 Create 才算提交。只提供公开论文信息，不要填写私人联系方式或患者资料。
- 在[待审核列表](https://github.com/Emo-gml/Awesome-Mental-Health-LLMs/issues?q=is%3Aissue+is%3Aopen+label%3Apaper-pending)打开申请，核实论文、作者、主题及链接。由有写权限的维护者在右侧 Labels 勾选 `paper-approved`。正文里的勾选无效。不收录则直接关闭 Issue。
- 审核流程读取勾选时的申请并在提交前复核。通过后更新根目录 README 和 `website/data/approved.json`，构建网站，发布成功后标记 `paper-added` 并关闭。投稿说明只在 Issue 展示。重复论文标记 `paper-duplicate` 并关闭。格式错误标记 `paper-invalid`，保留待审状态。
- 如申请内容有变、更正了格式或工作流失败，请检查 Actions 和最新申请。确认后取消再勾选 `paper-approved` 即可重试。已收录条目需通过仓库文件更正，取消勾选不会下架。定时检索 arXiv 和 PubMed 的通道与投稿审核独立运行。

## 数据和日常维护

提交标题统一使用简短英文。网站用 `Update website`，论文清单用 `Update papers`，说明文档用 `Update README`。

- 根目录 README 中的更新区、论文列表和数据集表格会在每次构建时重新解析。编辑 README 并推送 main 后会重新部署。在 main 分支定时或手动执行工作流时，脚本将网站已收录、README 尚未列出的论文按日期写入 Updates。v1.11 首次补录后，有新论文才新增版本并提交 `Update papers`。论文统一使用标题、期刊年份、主题标签和原文链接的列表格式，按规范化标题、DOI 和链接去重。请保留自动条目两侧不可见的 mindlit:papers 注释，网站据此保留原始来源和摘要。可在 website 中运行 `npm run build` 后执行 `python3 scripts/sync_readme.py` 预览变更。
- 每天北京时间及新加坡时间 07:17 计划执行增量检索。GitHub 可能延迟任务，长期无活动的公开仓库可能需要在 Actions 中重新启用计划。手动执行同一工作流也能补抓。
- 使用 [Europe PMC](https://europepmc.org/RestfulWebService) 检索 PubMed 记录，同时使用 [arXiv API](https://info.arxiv.org/help/api/index.html)。首次快照覆盖近 30 天候选。之后从各源上次同步日期往前多查 7 天，按链接保存结果，按规范化标题合并同名记录。基于关键词筛选，可能有遗漏或误收。数据源及纳入规则在 scripts/feeds.py 中，主题规则在 scripts/library.py 中。
- data/seed.json 保存首批候选，data/arxiv.json 和 data/aclanthology.json 是从原始论文页面提取的仓库文献元数据快照。仅有年份或年月时按已有精度显示。若标题和原链接疑似不符，页面使用“查找原文”按标题检索。摘要及论文权利归原作者或出版方。
- main 保存源码及工作流，gh-pages 保存静态网站及 feed.json 增量记录。Pages 由同一次工作流直接部署 website/dist。单个来源不可用时复用历史数据，两个来源同时失败时停止该次同步并保留已发布版本。

## 本地开发

需要 Node.js 22.12+ 和 Python 3.9+，Python 仅使用标准库。

```sh
cd website
npm ci
npm test
npm run dev
```

- `npm run sync` 联网更新本地 feed.json。
- `npm run build` 读取 feed.json，首次运行回退到 data/seed.json。生成单文件静态站。
- `npm test` 运行数据解析、检索、排序、增量更新和故障恢复测试。
