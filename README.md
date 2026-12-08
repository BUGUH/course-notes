# Course notes

静态课程资料库，无数据库或前端框架。公共来源只允许来自 catalog.json，待审稿保留在本地。

## 维护入口

- site-tools/site_config.json：学科与课程对应，唯一分类配置，不可重复列入同一门课。
- site-tools/library_index.py：索引 schema 2；按课程生成摘要命名的分片，以及 sitemap、robots。
- site-tools/render_pages.py：公共页、章节和目录；章节必须按顺序拼回全文。
- docs/library.css：统一界面布局。style.css 保留已核对的各册笔色和数学图形规则。
- docs/index.js：筛选联动、计数、URL状态与按需搜索；不输入关键词时不下载正文索引，最多并发3个分片。
- docs/reader.js：原图、公式阅读、目录定位及本地字号偏好，PDF.js延迟加载。

## 重建

运行 `python -B site-tools/build_site.py`；需系统 pdftotext，现有构建环境已提供。PDF.js版本和完整性固定在 pdf_library.py。设置 COURSE_NOTES_PACKS_DIR 可复用本地附件包。GitHub Actions构建Pages，附件按摘要核验，无需Node依赖。

catalog.json、已校正文、PDF及原图是验收边界。界面更新不能悄悄修改这些内容；新增资料先完成来源、数学、忠实性、隐私、完整性、题解顺序及排版验收。

## 索引与兼容性

search-index.json是轻量清单。课程分片绑定ID、PDF摘要和自身摘要。只折叠PDF提取文字的连续空白，可搜索字符保持一致；章节标题额外提供直达链接。请求失败时提示降级状态，题名及分类仍可使用。

全文、章节、旧章节别名、PDF地址保持稳定。无需JavaScript也可浏览课程、目录、全文及下载。HTML仅省略重复MathML命名空间属性；数学节点、TeX注释和下载文件字节保持不变。

验收覆盖：全文及公式与上版一致、内部链接、搜索范围和隐私、筛选交叉计数、网络失败、桌面及320/390宽度、明暗主题、字号、原图、打印和独立重建。

课程索引的课程、资料与章节数量从同一份已批准 catalog 和章节构建结果生成；不维护第二份课程清单。首页每份资料提供正文与章节入口，正文搜索定位会同步更新阅读链接。首页紧凑样式与课程卡片共用 library.css，不增前端依赖。
