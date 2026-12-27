# MC 现实树库 v2.1.2

面向 AI Agent 的 Minecraft 写实树木制作 Skill。根据现实树种、参考照片和使用场景独立设计树冠、主干、枝条及季相，结合非整格方块和近色材质组合，生成可导入 Axiom 的现实城市树木资产。

**先配置，再生成。** 输入树种和需求，调整可视化参数并确认后，Agent 按当前目标建模，交付 .schem、Axiom TXT 和离线预览。

[下载 Skill](mc-realistic-trees-v2.zip) · [离线配置器](mc-realistic-trees/configurator/index.html) · [中文使用说明](docs/使用说明.md) · [更新日志](CHANGELOG.md)

默认验证环境：Minecraft Java 1.21.11 · Fabric · Axiom。比例默认 1 米=1.25 格，可调 1～1.5 格；其他游戏版本需核对方块状态和 Axiom 兼容性。

## v2.1.2 更新

- 优化主干收细、根肩及横向、斜向和垂向枝干接续，避免半格断层或多余硬连接。
- 新增垂枝构造，支持错层枝轴、长短叶束与冻结关闭后的持久叶替代。
- 按可见颜色选择树皮与冠材，支持近色跨材质混用及可选绿色混合冠层；案例只作参考，不影响默认选择。
- 修复大体量 Axiom TXT 的编译长度问题，保留同一模型双格式导出和默认保护已有方块。

![水杉配色与材料搭配](docs/MC-Tree-v2.1.2-palette-method.png)

*离线体素预览及贴图均色示意，非游戏截图。*

[垂枝与接缝对照](docs/MC-Tree-v2.1.2-views-willow-final.png) · [本版新增示例包](mc-realistic-trees-v2.1.2-examples.zip) · [验证记录](docs/TEST-v2.1.2-palette-method.md)

## 样例

以下为离线体素几何预览（非游戏截图），样例目录也包含可用的 .schem、Axiom 脚本和源模型。

| 香樟 V4 | 二球悬铃木 V2 | 银杏 V3 |
| :---: | :---: | :---: |
| [19×18×17，566 格](mc-realistic-trees/assets/examples/camphor-v4/) | [25×21×21，821 格](mc-realistic-trees/assets/examples/plane-v2/) | [17×22×15，698 格](mc-realistic-trees/assets/examples/ginkgo-v3/) |
| ![香樟](mc-realistic-trees/assets/examples/camphor-v4/MR-001_香樟_V4_异材枝干型_预览.png) | ![法桐](mc-realistic-trees/assets/examples/plane-v2/MR-002_二球悬铃木_V2_丰冠型_预览.png) | ![银杏](mc-realistic-trees/assets/examples/ginkgo-v3/MR-003_银杏_V3_简约枝干型_预览.png) |

## 特点

- 根据现实树种独立设计冠形、主干、分枝及季相，而非原版树换色。
- 用固定种子的叶/空气白噪抽样塑造疏密自然、分层且有透空的冠层。
- 不局限于木材和树叶：善用墙、半砖、活板门、栅栏、植物、蜡烛等的形状与纹理。
- 从同一坐标模型导出 Sponge schematic v2 和 Axiom TXT，以及近似体素预览。
- 保留已认可的模型部分，按实测反馈局部修订；复用工具，降低重复生成与上下文负担。

## V2 配置工作流

输入目标 → AI 提取并预填参数 → 用户调整与确认 → 接收配置 JSON → 执行建模 → 交付与验收。

- 配置包括树种、场景、季节、参考照片、比例与尺寸、冠形、枝干、冠层密度、叶团碎化、方块材质、特殊冻结、精度、种子与导出格式。
- 可交互的 Agent 通过宿主支持的真实表单呈现，支持文件的 Agent 可以生成预填 HTML；普通聊天模型可使用独立配置器。不是所有 AI 平台均支持原生弹窗。
- HTML 只负责本地配置、校验、换算及 JSON/提示词导出，不会联网或调用 AI。确认后将 JSON/提示词及原始参考图片发送给原 Agent。
- 本轮用户最新明确要求及确认的结构化字段优先于模板默认值、Agent 自动补充的旧限制。冻结开关开启即允许依赖冻结的材质，关闭才排除。用户主动输入的冲突要求仅澄清对应项。
- 确认前不执行完整建模，降低反复生成与上下文负担；已认可的旧树局部优化不强制重复配置。模型能否减少额度消耗仍取决于平台。

## 快速使用

### 方式一：普通聊天模型

复制 [完整中文提示词](Prompt.zh-CN.md) 到项目指令或新对话，再发送树种、季节和参考照片。例如：

> 生成一棵成熟夏季黄山栾树，城市行道树，高约 11 米、冠幅约 8 米，现实 1 米对应 1.25 格。树干简约、冠层自然通透、少量花序点缀。只制作这一棵，交付 .schem、Axiom TXT 和预览。

具备代码执行和文件导出能力的模型可直接生成资产；其他模型可以输出完整可复制脚本。

### 方式二：支持 Agent Skills 的工具

下载 [V2.1.2 分享包](mc-realistic-trees-v2.zip)，解压，将其中完整的 `mc-realistic-trees/` 目录导入目标工具支持的 Skill 目录；或将目录交给能读取文件的 Agent，要求先读 [SKILL.md](mc-realistic-trees/SKILL.md)，再按需运行脚本。

### 方式三：独立 HTML 配置器（无需 Agent Skills 支持）

下载 [配置器 HTML](mc-realistic-trees/configurator/index.html)（在 GitHub 文件页点击 Download raw file，保存为 .html 后用浏览器打开），或解压 V2 分享包后打开 `mc-realistic-trees/configurator/index.html`。

1. 输入目标或选择树种，并点击“解析目标 / 推荐值”。常见树种可提示构造路线；复杂目标可由 Agent 依据本轮目标与研究预填。未明确的尺寸留空表示自动，不从历史案例补齐。
2. 调整尺寸、形态、密度、材质和输出类型。点击确认，打开配置摘要。
3. 下载 JSON 或复制完整交接提示词，返回当前 AI 对话发送。若有参考图片，同时附原图。
4. Agent 收到明确确认后执行造树工作流。生成前配置不等于已完成建模。

Agent 创建预填面板（在技能目录）：

```bash
python scripts/validate_config.py configurator/example-draft.json
python scripts/make_configurator.py --draft configurator/example-draft.json --output config-window.html
# 用户调整并返回 confirmed JSON 后
python scripts/validate_config.py config.json --require-confirmed
```

### 方式四：用 Python 导出自定义模型

进入技能目录，需要 Python 3.9+；预览另需 Pillow、完整 Lua 模拟验证需 Lua 5.4 动态库。

```bash
cd mc-realistic-trees
python scripts/export_tree.py assets/examples/plane-v2/model.json output/plane --name plane
python scripts/verify_tree.py output/plane
python -m pip install Pillow
python scripts/preview_tree.py output/plane/model.json output/plane/preview.png
```

详情见[数据格式与导出手册](mc-realistic-trees/references/export.md)及[形态和材质手册](mc-realistic-trees/references/design.md)。

## 在游戏中使用

- **.schem**：在 Axiom 编辑器中导入，预览并核对树干底部原点、空气处理与覆盖范围。
- **Axiom TXT**：将完整脚本复制到 Script Brush，点击树干正下方地面；默认仅写入空气位置。
- **特殊方块**：珊瑚、悬空植物与特殊连接状态等可能依赖 Force Place / No Updates，先在世界副本验证。计划刻、服务器规则和重载可能改变状态；金色珊瑚在 TXT 中有玻璃板替代选项。

## 验证与反馈

本版通过 39 项自动化测试、328 组构造回归、11 个当前示例的 NBT 回读与 Lua 模拟；Axiom 6.2.1 真实编译器及 JVM 模拟写入验证通过。此前编译故障的修复尚待实际游戏内放置、邻块更新和重载确认。三个经典案例也通过通用导出器的 NBT 往返、逐格一致性和 Lua 模拟执行检查。香樟 V4 曾在游戏中得到观感认可，悬铃木 V2 本轮仅复验离线结果；银杏 V3 是基于 V2 实测反馈的枝干简化改版，尚待客户端确认。不同客户端、材质包与冻结机制可能影响实际表现。

欢迎以树种、现实照片、游戏内截图、使用版本和问题位置提供反馈。遇到已认可的资产，优先定位并局部修改，不必重做整树。

## 历史版本

V1.0 [分享包](mc-realistic-trees-v1.zip) 保留供兼容和回退。V2.1.2 保留已认可的历史资产。

## 颜色优先与参考独立性

历史资产只用于主动展示或学习造型、选材思路。不得自动复制其 block IDs、调色板、色调、密度、比例、尺寸、种子、季节或默认配置；用户主动明确指定采用某个示例才可复用。新任务从本轮目标、真实树皮/叶片照片、当地季相和确认配置形成独立方案。先确认目标颜色与可见面（明度、色相、饱和度及纹理），再在允许的方块中找匹配截面的块，不受原木、石材、铜等类别或方块名称约束。粗干与细枝采用相近的实际可见色，可为符合真实树皮的自然渐变留小幅差异。云杉原木配云杉半砖并不一定一致；深橡木薄片、下界砖墙或其他相近色构件均可作为候选，不是固定配方。连接与冻结/非完整/装饰配置仍必须通过结构和状态验收。

配置器提供可选 bark_tone（树皮）和 foliage_tone（冠层）；自动由本轮目标/资料选定，不能使用历史风格。专用生成器根据真实原版贴图的不透明像素平均色及 CIELAB 色差进行分角色近似匹配，同形态与完整字面状态替换后重新验收；不是实时材质包/生物群系/光影模拟。若实际游戏中有差异，以用户实测修订。水杉的 MR-006 初代橙红色以及新的琥珀橙、橙金黄、锈红褐、自然绿混合冠层均是独立可选表现，而不是默认配方。需要细碎或羽状冠层时，按主体叶团、明暗过渡、边缘碎片及少量点缀独立筛选颜色接近而形态、透明度不同的候选；可以跨木系、玻璃和植物等材质，但不强制混用。遵守当次冻结、非整格及装饰开关；绿色目标可主动选择 geometry=mixed（持久叶材与经色差筛选的绿色活板门、半砖混合）；禁止全方块或非整格时只用近色叶材；其他多形态冠材可走独立 Agent 自定义建模路线，不把历史配方写成默认值。

明确指定色调优先于季节自动推荐；用户指定具体 block 或材质白名单时使用 material=custom 的独立 Agent 工作流，不得以自动排名替换。固定形状（如棕榈冠颈、滴水石）若无法满足目标色，说明差异并定制，不宣称已实现完全同色。植被优先且需要非绿秋叶时要明确原版持久叶色彩限制。

[MR-006 秋季水杉 V1](mc-realistic-trees/assets/history/mr-006-redwood-v1/README.md)（真实首版橙红色参考）；历史旧 TXT 不直接运行。
