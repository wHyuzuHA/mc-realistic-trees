# MC 现实树库 | Minecraft Realistic Trees

让真实树木以 Minecraft 体素资产的形式出现。这套面向 AI Agent 的造树工作流以城市道路与景观树为目标，通过植物形态研究、枝架设计、分层叶团与非完整方块搭配，制作可导入 Axiom 的写实树木。它不仅是一段提示词，还包含可复用的生成、导出及离线验证工具。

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

## 快速使用

### 方式一：普通聊天模型

复制 [完整中文提示词](Prompt.zh-CN.md) 到项目指令或新对话，再发送树种、季节和参考照片。例如：

> 生成一棵成熟夏季黄山栾树，城市行道树，高约 11 米、冠幅约 8 米，现实 1 米对应 1.25 格。树干简约、冠层自然通透、少量花序点缀。只制作这一棵，交付 .schem、Axiom TXT 和预览。

具备代码执行和文件导出能力的模型可直接生成资产；其他模型可以输出完整可复制脚本。

### 方式二：支持 Agent Skills 的工具

下载 [V1.0 分享包](mc-realistic-trees-v1.zip)，解压，将其中完整的 `mc-realistic-trees/` 目录导入目标工具支持的 Skill 目录；或将目录交给能读取文件的 Agent，要求先读 [SKILL.md](mc-realistic-trees/SKILL.md)，再按需运行脚本。

### 方式三：用 Python 导出自定义模型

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

三个案例均通过了通用导出器的 NBT 往返、逐格一致性和 Lua 模拟执行检查。香樟 V4、悬铃木 V2 曾在游戏中得到观感认可；银杏 V3 是基于 V2 实测反馈的枝干简化改版，尚待客户端确认。不同客户端、材质包与冻结机制可能影响实际表现。

欢迎以树种、现实照片、游戏内截图、使用版本和问题位置提供反馈。遇到已认可的资产，优先定位并局部修改，不必重做整树。
