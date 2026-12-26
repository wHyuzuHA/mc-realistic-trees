# 数据格式、导出与验收

V2.1.0 新增可选字段、专用枝架路径及限制校验。先参见[构造与验证手册](architecture.md)。原有团冠与历史导出说明仅适用于相应路径。


## 依赖
Python 3.9+；导出 .schem/TXT 仅需标准库。验证器有独立 NBT 解码，完整 Lua 模拟还需要系统可发现的 Lua 5.4 动态库（例如 Linux 的 liblua5.4），若没有将明确显示未验证 Lua。预览器需 Pillow（`python -m pip install Pillow`）。已有示例的几何程序也依赖 Pillow。

## 稀疏数据模型
JSON 示例（仅说明结构，是三格教学示例而非成品）：
```json
{
  "scale": 1.25,
  "blocks": [
    [0, 0, 0, "minecraft:spruce_wood[axis=y]"],
    [0, 1, 0, "minecraft:spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false]"],
    [0, 2, 0, "minecraft:oak_leaves[distance=7,persistent=true,waterlogged=false]"]
  ],
  "wood": [[0,0,0],[0,1,0]],
  "colors": {"spruce_wood": [103,76,50], "spruce_fence": [117,83,51], "oak_leaves": [76,111,44]}
}
```
- 坐标整数、每格唯一、无显式 air。树干基部必须包含 (0,0,0)，所有 y≥0。地面在 y=-1，x 横轴、z 纵深。wood 为枝架坐标，供裸枝预览与优先放置使用；colors 为不含 minecraft: 前缀的近似 RGB，非游戏真实纹理。
- 完整方块状态采用 `minecraft:id[prop=value,...]`。工具排序属性并执行格式、坐标、边界基本检查，不具备 Minecraft 实际注册表；生成新材质时必须核查版本 block id 和允许的状态。暂不包含模组方块、方块实体 NBT、实体，不用这些限制替代游戏本身的能力。
- 原点 (0,0,0) 对应树干第一格；TXT 点击原点下方地面。schem 使用几何 Offset，在 Axiom 粘贴预览中核对基部和空气影响。文件为 Java 1.21.11 Sponge schematic v2（DataVersion 4671），其他版本请核对后适配，不能只改文件名。

## 命令（在技能目录下）
```bash
python scripts/export_tree.py assets/examples/plane-v2/model.json output/plane --name plane
python scripts/verify_tree.py output/plane
python scripts/preview_tree.py output/plane/model.json output/plane/preview.png
```
每棵新树创建自己的 JSON 与独立输出目录（验证器检查该目录的首个 .schem 和 Axiom TXT，避免混放多种树）。输出 3D 模型、.schem、TXT。预览可独立执行，显示双视角和裸枝架；部分方块轮廓及颜色采用近似表现，缺少颜色时显示灰色并提示补充。可直接运行示例目录的 build.py 学习枝架路径与白噪叶团算法，但新树种仍需独立设计参数。示例自带原本的导出器和经过迭代的文件；通用导出器的 TXT 是同坐标状态的另一种写法，不要求文件字节相同。

## 使用
- .schem：Axiom Editor 的文件/蓝图功能导入，先在预览定位树干；确认空气/替换配置，在空地或世界副本测试。
- TXT：复制完整脚本到 Axiom Script Brush 界面，点击树干正下方地面。默认不写空气、不覆盖已有块；如选择允许覆盖，只会改目标非空气格，但仍需备份。已有旧树不宜直接重复整棵覆盖，优先原位增量修复。
- 需要冻结的细节（珊瑚、悬空草、特殊墙/栅栏连接、活板门等），按 Axiom 版本使用 Force Place / No Updates，在测试副本确认。不保证重载、服务器更新或计划刻后仍保留。
- 通用 TXT 的“冻结黄色珊瑚”关掉后，把 horn coral/fan 同坐标替换成黄玻璃板；不更改其他位置。默认开启时与 schematic 一致。示例原有 TXT 还可能有额外装饰开关。

## 检查
- 验证工具独立解码 Sponge v2 的 NBT、palette、VarInt、Offset、坐标，比对每格。Lua 5.4 通过模拟 Axiom API 执行，核对默认完整模型、已有方块保护和金色珊瑚替代。此测试不访问真实 Axiom，也不是实际游戏测试的代替品。
- 再人工看双视角与骨架：叶团分布、枝下净空、枝干过渡、不同方向是否有不自然的平面、色斑或巨型叶块。关注冻结状态有意的可见几何，不把所有非完整方块都当作整格立方体。
- 增量修改以旧模型坐标状态为依据；单独验证改动集合和不应变动区域完全一致。补丁必须验证目标旧树、拒绝错误原点与意外的旧状态，且重复执行不产生额外变化。
