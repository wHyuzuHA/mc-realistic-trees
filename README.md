# MC 现实树库 | Minecraft Realistic Trees V2.1.0

想种一排秋天的水杉，做一棵横着伸出去的迎客松，或者给海边加几棵枣椰？现在这三种树各有自己的长法。平时选树种和尺寸就可以了。想细调，再展开枝层、冠台和叶轴选项。

| 水杉 · 直立层冠 | 迎客松 · 偏轴展枝 | 枣椰 · 放射叶轴 |
|---|---|---|
| ![水杉](mc-realistic-trees/assets/studies/tiered/run/preview.png) | ![迎客松](mc-realistic-trees/assets/studies/bonsai/run/preview.png) | ![枣椰](mc-realistic-trees/assets/studies/palm/run/preview.png) |
| [11 × 27 × 10](mc-realistic-trees/assets/studies/tiered/) | [25 × 13 × 11](mc-realistic-trees/assets/studies/bonsai/) | [15 × 27 × 13](mc-realistic-trees/assets/studies/palm/) |

上图为独立合成的离线示意，尚未实机验证。新 CLI 支持这三条路径，其他树型继续由 Agent 结合资料建模。可选择保留枝架、禁用冻结或只生成指定格式。[参数、运行与测试](mc-realistic-trees/references/architecture.md) · [发布与验收](docs/RELEASE-v2.1.0.md)

让真实树木以 Minecraft 体素资产的形式出现。这套面向 AI Agent 的造树工作流以城市道路与景观树为目标，通过植物形态研究、枝架设计、分层叶团与非完整方块搭配，制作可导入 Axiom 的写实树木。它不仅是一段提示词，还包含可复用的生成、导出及离线验证工具。

**先配置，再生成。** 先让 AI 提取你的初始目标，再调整参数、确认配置，最后生成树木。支持可离线打开的 HTML、统一 JSON 协议和普通提示词。

[下载 V2.1.0 Skill](mc-realistic-trees-v2.zip) · [配置器 HTML（下载后打开）](mc-realistic-trees/configurator/index.html) · [中文使用说明](docs/使用说明.md) · [更新日志](CHANGELOG.md)

默认环境：Minecraft Java 1.21.11 · Fabric · Axiom。现实 1 米对应 1～1.5 格，默认 1.25 格/米。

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

下载 [V2.1.0 分享包](mc-realistic-trees-v2.zip)，解压，将其中完整的 `mc-realistic-trees/` 目录导入目标工具支持的 Skill 目录；或将目录交给能读取文件的 Agent，要求先读 [SKILL.md](mc-realistic-trees/SKILL.md)，再按需运行脚本。

### 方式三：独立 HTML 配置器（无需 Agent Skills 支持）

下载 [配置器 HTML](mc-realistic-trees/configurator/index.html)（在 GitHub 文件页点击 Download raw file，保存为 .html 后用浏览器打开），或解压 V2 分享包后打开 `mc-realistic-trees/configurator/index.html`。

1. 输入目标或选择树种，并点击“解析目标 / 推荐值”。常见树种可以自动给出历史案例推荐值；复杂目标可由 Agent 预填。没有历史案例的数值留空表示自动。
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

三个案例均通过了通用导出器的 NBT 往返、逐格一致性和 Lua 模拟执行检查。香樟 V4 曾在游戏中得到观感认可，悬铃木 V2 本轮仅复验离线结果；银杏 V3 是基于 V2 实测反馈的枝干简化改版，尚待客户端确认。不同客户端、材质包与冻结机制可能影响实际表现。

欢迎以树种、现实照片、游戏内截图、使用版本和问题位置提供反馈。遇到已认可的资产，优先定位并局部修改，不必重做整树。

## 历史版本

V1.0 [分享包](mc-realistic-trees-v1.zip) 保留供兼容和回退。V2.1.0 保留原有三个历史资产。
