# YLE 儿童英语学习材料

面向剑桥少儿英语（YLE，Young Learners English）的英汉学习材料与打印工具。项目包含 65 篇双语故事、1315 个词典词条，以及用于生成 A4 故事讲义和双面单词卡的 Python 脚本。

## 项目内容

- **65 篇双语故事**：英文课文、中文翻译、本篇词表、小知识和学习评分表。
- **三级词汇**：覆盖 Pre A1 Starters、A1 Movers、A2 Flyers，共 1315 个词条（1310 个唯一单词，部分单词含多个义项）。
- **687 张精选单词卡内容**：包含例句、中文意译和 emoji 图示配置。
- **可打印 PDF 生成器**：通过本机 Google Chrome 将 HTML 转成 PDF，不依赖第三方 Python 包。
- **本地 SVG 图片缓存**：收录 483 个 Twemoji 文件，已有内容可以离线生成。

## 目录结构

```text
yle/
├── YLE-Stories/                 # 65 篇故事及总目录
├── YLE-Flyers-儿童英语词典.md    # 单词卡使用的词典源数据
├── flashcards-extras.json       # 精选例句、中文意译和 emoji 配置
├── flashcard-images/            # Twemoji SVG 本地缓存，纳入版本控制
├── build_pdf.py                 # 故事讲义生成器
├── build_flashcards.py          # 单词卡生成器
└── pdf/                         # 可下载的 PDF 成品，纳入版本控制
```

## PDF 成品

仓库保留可以直接下载和打印的 PDF：

| 材料           | 文件                                                     |
| ------------ | ------------------------------------------------------ |
| 65 篇故事合订本    | [YLE-Stories-Print.pdf](pdf/YLE-Stories-Print.pdf)     |
| Starters 单词卡 | [flashcards-starters.pdf](pdf/flashcards-starters.pdf) |
| Movers 单词卡   | [flashcards-movers.pdf](pdf/flashcards-movers.pdf)     |
| Flyers 单词卡   | [flashcards-flyers.pdf](pdf/flashcards-flyers.pdf)     |
| 6 张单词卡示例     | [flashcards-sample.pdf](pdf/flashcards-sample.pdf)     |

65 个单篇故事 PDF 也保存在 [`pdf/`](pdf/) 目录中。打印单词卡前，请先阅读下方的双面打印建议。

## 环境要求

- macOS
- Python 3.9 或更高版本
- Google Chrome，安装路径为 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`

两个脚本只使用 Python 标准库，无需执行 `pip install`。中文字体优先使用 macOS 自带的 PingFang SC。若要在其他系统上运行，需要修改两个脚本中的 `CHROME` 路径，并检查中文字体配置。

## 快速开始

在项目根目录创建并启用虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

虚拟环境只用于隔离本机 Python 环境；项目没有额外的包依赖。后续命令也可以直接使用系统中的 `python3`。

## 生成故事讲义

```bash
# 生成第 01 篇，输出 pdf/01-*.pdf
python3 build_pdf.py --story 01

# 每篇故事分别生成一个 PDF
python3 build_pdf.py --all

# 将全部故事合并为 pdf/YLE-Stories-Print.pdf
python3 build_pdf.py --combined
```

每篇故事生成两页 A4：第一页是英文课文和词表，第二页是中文翻译、小知识和学习记录。

## 生成单词卡

```bash
# 生成 6 张示例卡片
python3 build_flashcards.py --sample

# 生成指定单词，多个单词用英文逗号分隔
python3 build_flashcards.py --words rocket,penguin

# 生成 Movers 级别的全部精选卡片
python3 build_flashcards.py --level movers

# 分别生成 Starters、Movers、Flyers 三个级别的 PDF
python3 build_flashcards.py --all-levels
```

结果保存在 `pdf/`。每张 A4 排 6 张卡片（2 列 × 3 行），正面是单词、音标、词性、中文释义和例句，背面是图片与级别标记。批量模式只收录 `flashcards-extras.json` 中配置了 emoji 的精选单词。

### 打印建议

- 纸张选择 **A4**，缩放选择 **100% / 实际大小**，不要使用“适应页面”。
- 单词卡选择 **双面打印、沿长边翻转**。背面已按行左右镜像，以对应正面的卡片位置。
- 先用 `--sample` 打印一份，确认正反面位置无误后再批量打印。

## 维护源内容

### 故事

故事位于 `YLE-Stories/`，文件名采用 `两位编号-英文标题.md`。`00-目录.md` 是总目录，不参与 PDF 生成。

生成器依赖以下 Markdown 结构，修改时应保留：

- `# 编号 · 英文标题` 和紧随其后的中文二级标题
- `### 英文课文`
- `### 中文翻译`
- `### 本篇覆盖的词表单词…`，下方使用四列表格
- `### 今天学到的小知识…`

英文课文中的 `**单词**` 会在 PDF 里显示为加粗词表词。

### 词典与精选内容

- `YLE-Flyers-儿童英语词典.md` 提供音标、词性、中文释义、英文解释和级别。
- `flashcards-extras.json` 以单词为键，使用 `emoji`、`sentence`、`cn` 三个字段配置图片、例句和中文意译。
- 指定单词生成时，缺少 `sentence` 会回退到词典英文解释，缺少 `emoji` 则不显示图片。
- 新 emoji 会尝试从 Twemoji CDN 下载到 `flashcard-images/`；如果新增本地缓存，应与对应内容一起提交。

## Git 管理约定

- 提交源代码、Markdown、JSON 和需要复现结果的 SVG 资源。
- 不提交 `.venv/`、Python 缓存、编辑器配置或 `.DS_Store`。
- `pdf/` 是供直接下载的成品，纳入版本控制；修改源内容或生成脚本后，应重新生成相关 PDF，并在同一次提交中更新。
- 文本文件统一使用 UTF-8 和 LF 换行，规则由 `.gitattributes` 管理。
- 新功能或内容修改尽量在独立分支进行，保持小步提交，每次提交只处理一个明确目的。
- 提交信息建议采用 Conventional Commits，例如 `docs: 完善打印说明`、`feat: 支持新的故事编号`。

## 贡献者

- [uni8wolf](https://github.com/uni8wolf) — [sgsar818\@gmail.com](mailto:sgsar818@gmail.com)

## 许可证

本项目按内容类型分别授权。以下许可仅适用于 **uni8wolf 的原创内容**，不改变第三方材料的原有权利与许可。

| 内容范围                                                                        | 许可证                          |
| --------------------------------------------------------------------------- | ---------------------------- |
| `build_pdf.py`、`build_flashcards.py`                                        | [MIT](LICENSE)               |
| `YLE-Stories/` 中的原创故事、`flashcards-extras.json` 中的原创例句与中文意译，以及 PDF 中的原创文字与版式 | [CC BY 4.0](LICENSE-CONTENT) |

使用原创内容时，请注明 **uni8wolf**、保留相应许可说明，并在修改内容时注明所作修改。CC BY 4.0 允许复制、改编和商业使用，不要求修改后的内容采用相同许可。

### 第三方素材

- 单词卡图片使用 [Twemoji](https://github.com/twitter/twemoji) v14.0.2，原作者为 Twitter, Inc. 及其他贡献者，依据 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。SVG 文件保存在 `flashcard-images/`，生成时内联并设置显示尺寸；单词卡 PDF 背面也带有署名和许可链接，便于单独分发时保留来源。
- 词表、引用文字及其他第三方材料不纳入上述项目许可，其权利与使用条件仍归各原权利人。
