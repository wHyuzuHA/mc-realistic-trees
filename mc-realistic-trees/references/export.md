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
每棵新树创建自己的 JSON 与独立输出目录（双格式验证要求目录中只有一份 .schem 和一份 Axiom TXT）。输出 3D 模型、.schem、TXT。预览可独立执行，显示双视角和裸枝架；部分方块轮廓及颜色采用近似表现，缺少颜色时显示灰色并提示补充。可直接运行示例目录的 build.py 学习枝架路径与白噪叶团算法，但新树种仍需独立设计参数。示例自带原本的导出器和经过迭代的文件；通用导出器的 TXT 是同坐标状态的另一种写法，不要求文件字节相同。

## TXT 编译体量与复验

新导出使用 `scripts/axiom_txt.py` 的 RLE1 模板。输入为完整状态和整数坐标。先按 wood 分组，再按状态、Y、Z、X 排序，只合并同一行中同状态的连续 X。每条记录保存调色板编号、相对于模型最小角的线性起点和长度。Lua 还原时补回最小角与点击原点，Y 加一。每格独立检查空气。状态名和属性也是分段数据，解析到运行时小表，保留旧珊瑚替代开关。

- 单段最多 4,096 个 ASCII 字节，按完整记录切分。调色板与行程共用 96 次调用预算。脚本只有两段固定解码函数，模板不允许随坐标或属性数展开调用、巨型表、函数或静态拼接表达式。
- 单状态最长 512 字节，最多 512 种非空气状态、32,768 个放置格，TXT 总长不超过 400 KiB。所有条件同时适用。稀疏模型可能先碰到段数限制。现有 Schem 尺寸限制保留。
- 超限时在写出新 TXT 前拒绝。可从相同模型执行 `python scripts/export_tree.py model.json output/schem --schem-only`，再用 `python scripts/verify_tree.py output/schem --schem-only`。保留全精度，不改配置。请选空目录以免误用旧 TXT。
- `verify_tree.py` 对新 TXT 复建模板并校验数据和上限。仅按摘要识别原有六份归档脚本，单独做兼容回归。Lua 5.4 使用模拟 API 逐格核对实际写入次序、多处已有方块保护、显式覆盖和珊瑚替代。Lua 通过不代表 JVM 装载成功。
- 修改导出模板、预算或目标编译器时，在 JDK 21 上运行下方真实编译检查。只使用可信的本地脚本和依赖。需自行提供 Axiom 6.2.1 对应 1.21.11 的 JAR 及 Commons Lang 3.12.0。工具验证依赖摘要，包内不分发 JAR。默认用 PATH 上的 JDK，另可指定 `--runtime` 指向目标 Java 21 可执行文件。更换版本后需重新确认接口与测试基线。

```sh
python -m unittest discover -s tests -v
python scripts/regress_willow.py
python scripts/willow_examples.py output/trees
python tests/check_axiom.py /path/to/axiom.jar /path/to/commons-lang3-3.12.0.jar output/trees
```

可额外传入 `--baseline` 和原 willow-final 示例根目录进行逐字节及写入顺序比较。比较原包近景图时，第三个位置参数请用解压后的 compiler-fix 示例根目录。真实编译检查使用模组内的 LuaC、JavaGen 与 LuaJavaLoader，检查所有生成类，包括内部类与静态初始化器。保守阈值为每方法 Code ≤ 8,192 字节、每类常量池计数 ≤ 2,048、每项修改版 UTF-8 ≤ 4,096 字节、生成类数 ≤ 3。检查后在模拟方块接口上执行编译产物。未启动游戏，不验证客户端 UI、实际注册表或世界更新。

## 使用
- .schem：Axiom Editor 的文件/蓝图功能导入，先在预览定位树干；确认空气/替换配置，在空地或世界副本测试。
- TXT：复制完整脚本到 Axiom Script Brush 界面，点击树干正下方地面。默认不写空气、不覆盖已有块；如选择允许覆盖，只会改目标非空气格，但仍需备份。已有旧树不宜直接重复整棵覆盖，优先原位增量修复。
- 需要冻结的细节（陆上活珊瑚、悬空草、强制墙/栅栏连接等），按 Axiom 版本使用 Force Place / No Updates，在测试副本确认。不保证重载、服务器更新或计划刻后仍保留。
- 通用稀疏模型（非 tree-2.1）的 TXT 中，“冻结黄色珊瑚”关掉后，把 horn coral/fan 同坐标替换成黄玻璃板；不更改其他位置。默认开启时与 schematic 一致。示例原有 TXT 还可能有额外装饰开关。

## 新模型检查

`sections=3` 的 `joints` 指明木质接头。`joint_accents` 单列接缝修饰，必须属于 detail，且在同一个跨高差斜接的两端都有足够实接面积。导出与回读都执行此项检查。旧候选里只贴一端的薄片会触发错误，请从原确认配置重新生成到独立目录，勿覆盖已认可资产。冻结关闭时，竹、垂滴叶及茎、特殊墙栅横臂等依赖状态在导出前被拒绝。普通上下半活板门可以用于支撑。

## 检查
- 验证工具独立解码 Sponge v2 的 NBT、palette、VarInt、Offset、坐标，比对每格。Lua 5.4 通过模拟 Axiom API 执行，核对默认完整模型、已有方块保护和金色珊瑚替代。此测试不访问真实 Axiom，也不是实际游戏测试的代替品。
- 再人工看双视角与骨架：叶团分布、枝下净空、枝干过渡、不同方向是否有不自然的平面、色斑或巨型叶块。关注冻结状态有意的可见几何，不把所有非完整方块都当作整格立方体。
- 增量修改以旧模型坐标状态为依据；单独验证改动集合和不应变动区域完全一致。补丁必须验证目标旧树、拒绝错误原点与意外的旧状态，且重复执行不产生额外变化。
