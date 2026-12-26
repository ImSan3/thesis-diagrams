# thesis-diagrams · 计算机论文改图

这是一个供Codex使用的论文插图重绘技能。它根据Word论文的图题、原图和正文梳理业务关系，用draw.io重新绘制黑白插图，将新图放回正文，并把原图嵌入对应的Word批注。

## 安装

将仓库放入Codex的个人技能目录。在macOS或Linux终端运行以下命令。

```sh
git clone https://github.com/ImSan3/thesis-diagrams.git "${CODEX_HOME:-$HOME/.codex}/skills/thesis-diagrams"
```

安装Python 3和draw.io桌面版，并在Codex使用的Python环境中安装依赖。

```sh
python3 -m pip install lxml Pillow PyMuPDF
```

导出脚本会查找命令行中的drawio或draw.io，也会尝试macOS的默认安装位置。其他位置可通过环境变量`DRAWIO`指定可执行文件。建议使用已安装宋体的环境，并用Word或LibreOffice检查分页。

## 使用

新开Codex对话，附上最新保存的.docx论文，发送以下指令。

> $thesis-diagrams 处理这篇论文。

也可以指定图号和范围。

> $thesis-diagrams 只重绘图3.1和图4.3，保留原图批注，其他图片不变。

默认交付另存的Word文件、高清PNG和可编辑的draw.io源文件。正文图片保持原宽并按比例缩放，高度变化可能影响分页。打开Word的审阅窗格可查看原图。

## 支持的图形

- 功能结构图采用横排模块和竖排子功能。
- 总体架构图展示系统分层、组件和外部服务。
- 业务和算法流程图标明判断条件、分支与回退路径。
- 用例图展示参与者、系统边界及角色关系。
- E-R图展示实体、联系和基数。

系统截图、校徽和统计图默认保留。仓库附带库存管理与园区运营两套可编辑示例。Codex负责理解论文、选择需要重画的插图并编排图形，脚本负责定位图片、导出、替换和核验。浮动图、组合图及旧版Word图形需要按文档结构单独处理。

## 文件

- `SKILL.md`包含任务流程和验收要求。
- `assets/`包含两份多页draw.io参考图。
- `scripts/diagram.py`提供绘图函数。
- `scripts/export.py`批量导出高清PNG和预览图。
- `scripts/paper.py`扫描Word图片，按映射回填并核验原图批注。

重绘后请结合正文核对业务规则、权限、实体关系和分页。公开分享修改后的论文前，注意批注中仍保存着原图。
