# Markdown 文档构建流程

Conda env: `godot-docs`

## 一键执行（推荐）

在 `godot-docs` 环境下，于项目根目录运行：

```
python markdown_doc_build/build_all.py
```

可选参数：

- `--skip-build`：跳过 Sphinx 构建，复用现有 `markdown_docs/` 输出，仅跑后处理（步骤 2-5）。

## 流程说明（build_all.py 依次执行 5 步）

### 1. Sphinx 构建
```
python -m sphinx -T -j auto -b markdown -c markdown_doc_build/sphinx_conf -a --no-color -d _build/doctrees -D language=en . markdown_docs
```
生成 `markdown_docs/` 下全部 `.md`。完整日志写入 `markdown_doc_build/build.log`。

- `-T` 出错时输出完整 traceback，方便定位。
- `-j auto` 使用自动数量的并行工作进程。
- `-b markdown` 选择 Markdown builder。
- `-c markdown_doc_build/sphinx_conf` 使用包装配置，执行根目录 `conf.py` 后加载 `md_ext`。
  执行根配置时临时切回项目根目录，保证 `_extensions` 和本地化图片钩子的 cwd 路径正确，
  然后恢复工作目录；清空 Markdown 构建不使用的 HTML 静态资源、额外文件和 logo 配置。
- `-a` 每次重写全部页面，确保 translator 改动生效，即使 `.rst` 的时间戳没有变化。
- `--no-color` 日志不包含 ANSI 颜色控制码。
- `-d _build/doctrees` 保存 Sphinx doctree 缓存。
- `-D language=en` 固定生成英文文档。

### A. 修复内容丢失（md_ext.py）

项目内继承 `sphinx_markdown_builder` 的 translator，通过 `app.set_translator` 注册：
- `abbreviation`、`desc_optional` 渲染子节点，保留缩写、类方法限定词和 JavaScript 可选参数。
- `tip`、`danger`、`caution` 按原 builder 的样式输出四级标题和正文。
- `caption` 独立成段并用斜体保留图注、图片署名和代码块标题；`centered` 独立成段。
- `video_node` 输出 `[Video: alt 或 caption](src)`，`meta` 静默跳过。
- 无 `thead` 的表格使用空表头，全部正文行仍为数据行。
- 图片使用真实 alt，缺省为空字符串。

扩展声明并行读取、并行写入安全，不需要修改 site-packages 或根目录 `conf.py`。

### 2. 清理 Markdown（clean_md.py）
按顺序处理（先删 🔗 再剥锚点链接，避免裸 🔗 残留）：
- HTML 注释：`<!--[\s\S]*?-->[\r\n]*`
- 独立锚点行：`<a id="[^"]*"></a>\n+`
- 行末 🔗 永久链接图标：`[ \t]*\[🔗\]\([^)]*\)[ \t]*$`（MULTILINE）。纯 UI 噪声，全删。
- 页内参照死链：`[text](#anchor)` → 剥壳留 `text`。因上一步已删 `<a id>` 着地点，
  这些指向 `#...` 的链接已失效；跨文件链接 `[text](file.md#anchor)`（不以 `#` 开头）保留不动。
  标签允许在段落内跨行，但不能跨空行。嵌套标签只允许一层，避免 BBCode 表格中的多个方括号被当作一个长标签。

（注：表格单元格内、无换行结尾的内联 `<a id>` 不匹配该正则，会被保留。）

逐文件读取原始字节并把 CRLF 统一为 LF，输出按字节比较后写入，使用 `newline=''`。
即使正文无需清理，也会修正 Windows 文本模式生成的 CRLF。

### 3. 紧凑 Markdown 标记（B，compact_md.py）

仅在围栏代码块（``` 或 ~~~，围栏长度不限）和内联代码之外处理：
- `class_*.md` 的本地链接去掉链接标记，保留标签文本。
- 其他本地 `.md` 链接去掉死的 `#fragment`，外部链接保持不变。
- 表格竖线 `|` 两侧的空格和制表符压缩为一个空格，分隔行统一为 `|---|---|` 并保留冒号对齐。
- 每次读写使用 `newline=''`，脚本可重复执行并报告变更文件数、压缩前后字符数和节省百分比。

### 4. 图片、视频归集 + 引用重写（migrate_images.py）
- 把所有被引用的图片和视频汇总到 `markdown_docs/img/`，包括 `.webm`、`.mp4`、`.ogv`。
- 重写 md 中的全部图片引用，如 `about/img/unstable.png` → `img/unstable.png`。
- 同名不同内容的图片冲突，用 `_N` 后缀消歧（避免互相覆盖）。
- 清理 Sphinx 重新生成的各子目录 `img/`，以及 `img/` 下的 0 字节占位图。

### 5. 校验（verify.py）
检查每个 `img/...` 引用都有对应文件；存在断链或越界引用时以非 0 退出码失败。
（未被本地引用的"孤儿图"仅告警，不算失败。）

## 辅助脚本（非主流程，分析用）
- `analyze.py`：统计源图片的同名冲突情况。
- `survey_refs.py`：统计 md 中图片引用的各种形态。
