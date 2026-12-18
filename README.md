# BUGUH 的个人网站与博客

个人主页、文章、数学专题与关于；部署沿用 BUGUH/course-notes 和 GitHub Pages。无数据库、无前端框架、无新增运行依赖。

## 维护入口

- `site-tools/site_config.json`：站点标识、导航、首页选文、唯一学科配置。
- `catalog.json`：已批准数学版本；正文、公式、图像和附件保留摘要校验。
- `content/articles.json`：普通文章的单一元数据清单。正文放在 `content/posts/`，仅构建 `status: approved` 且 SHA-256 匹配的版本。
- `site-tools/personal_pages.py`：首页、关于页、统一公开内容索引 `content-index.json`。
- `site-tools/blog_content.py`：无额外依赖的基础 Markdown 适配；支持段落、标题、单层列表、引用、代码块、链接、粗体与斜体。原始 HTML 转义；行内代码按字面保留，链接参数只转义一次。复杂数学继续复用现有 LaTeX/已核网页流程。
- `site-tools/render_pages.py`：文章、数学系列与旧地址兼容；章节逐字拼回全文。
- `site-tools/library_index.py`：从已批准网页正文与 TeX 注释生成课程分片，搜索定位真实小节；没有网页正文的资料才使用 PDF 文本回退。
- `docs/library.css`：共享布局；`docs/style.css` 保留已核笔色和图形规则。

## 新写一篇普通文章

运行 `python -B site-tools/new_post.py my-article "文章标题"`。命令在站点目录之外的 `writing-drafts/my-article/` 创建空正文和元数据，不会进入网站构建。

运行 `python -B site-tools/preview_post.py my-article --serve`，打开命令显示的本地网址即可预览。修改正文或元数据后刷新页面，会重新读取草稿；排版、目录和明暗主题复用网站现有样式。不加 `--serve` 时只生成预览文件。预览保存在该草稿的 `preview/` 中，不读取元数据里的公开目标路径，也不修改草稿状态或公开清单。

直接编辑 `article.md` 和 `metadata.json`。日期允许为空；不要用构建日期替代写作日期。可设栏目、系列/顺序、标签、摘要与可选下载，不要求先制作 PDF。当前基础适配不支持嵌套列表、Markdown 表格或自动数学转写；有这些需要时应先完善适配并校对输出。

正文完成并确认可以公开后，将该份 Markdown 放到 `content/posts/<slug>.md`；在 `content/articles.json` 登记元数据，将 `status` 设为 `approved`，用文件实际 SHA-256 填写 `sha256`。任何后续正文修改都会阻止构建，直到该版本重新校对并更新摘要。未获授权的内容不应复制进此公开源目录。构建会把文章加入同一个列表、正文搜索、内容索引、站点地图和 RSS。

## 构建与旧链接

运行 `python -B site-tools/build_site.py`。设置 `COURSE_NOTES_PACKS_DIR` 可复用已有本地附件缓存；PDF.js 继续固定版本并核验完整性。数学数据无需重复转写或编译。

首页 `index.html`、文章列表 `posts.html`、数学 `courses.html`、关于 `about.html`。旧 `index.html?...` 搜索链接会转到列表并保留筛选状态；旧全文、章节、系列、原页锚点与下载 URL 均保留。主要导航、正文和列表无需 JavaScript 可读。

RSS 保留已有数学文章 GUID；普通文章按稳定 ID 订阅，不按扫描页发布，也不以重建制造新文章。私有来源证据、签核、草稿和工程进度不得放到 `docs/`。

## 验收原则

初始界面改版以 2026-12-08 的 28 份/15 课/382 章/11,768 公式为保留基线；后续公开范围以已批准的 `catalog.json` 为准。布局检查覆盖 1360/390/320 宽度、深浅主题与字号、正文搜索及错误状态、章节导航和原图。界面改版不替代新增资料的数学、忠实性、来源、隐私、完整性、题解顺序与排版验收。
