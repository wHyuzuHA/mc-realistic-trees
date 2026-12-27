# MC 现实树库 v2.1.2

## 编译修复候选 · 等待客户端确认

请停用 willow-final 的允许冻结垂枝 TXT。在本轮示例包中选 `weeping/weeping_Axiom.txt`，应以 `$once$` 和 `-- MC-TREE RLE1` 两行开头，文件大小 16,025 字节。完整复制一次，在副本空地点击地面。保留原冻结设置，先确认编辑器编译、点击放置和默认保护，再观察邻块更新与重载。若实机仍有异常，请保留新日志。用户确认前不发布。

## 修复内容

以 willow-final 源码 ZIP 为基线，SHA256 为 `ad288817d3db4a0627737919bbac04c6b45c7db314e3d1509656a13406236acc`。只调整通用 TXT 导出、验收及文档。旧脚本在类装载阶段就已失败。改用有上限的调色板与行程数据串，两段固定函数处理全部状态与坐标。单棵一份 TXT，木质先放，默认保护已有方块。未改树形、叶量、材料、开关、种子或 Schem。

## 真实编译与离线验证

使用 [Axiom 6.2.1 / MC 1.21.11](https://modrinth.com/mod/axiom/version/PpbNPPKF) 发布 JAR，并核对发行文件 SHA512。运行环境为 Linux x64 Zulu OpenJDK 21.0.7+6，另复跑 OpenJDK 21.0.13.1。使用模组内 LuaC、JavaGen、LuaJavaLoader 和 BCEL。按默认值展开笔刷宏，逐类读取全部方法的 Code 长度，实际装载并执行新版类。游戏方块 API 使用模拟对象。未启动 Minecraft、Fabric 或 Axiom 编辑器。

| 输入 | 非空气格 | TXT 字节 | 顶层方法 Code 字节 | 所有类最长方法字节 | 结果 |
|---|---:|---:|---:|---:|---|
| 旧允许冻结 | 1,220 | 30,597 | 79,342 | 超过 65,535 | 复现 ClassFormatError |
| 新允许冻结 | 1,220 | 16,025 | 223 | 653 | 装载、逐格写入通过 |
| 旧关闭冻结 | 668 | 17,035 | 42,450 | 未单列 | 装载成功 |
| 新关闭冻结 | 668 | 9,308 | 206 | 653 | 装载、逐格写入通过 |
| 离散多状态 | 28,500 | 390,214 | 1,787 | 1,787 | 512 状态、96 段，逐格通过 |
| 两条长行程 | 32,768 | 1,353 | 189 | 653 | 两条各 16,384 格，逐格通过 |

- 8 个示例逐目录与 willow-final 比对。模型、Schem、预览字节一致，原 TXT 的放置顺序、坐标和完整状态与新版编译产物一致。另复验 6 个历史模型的新旧导出。32 份历史资产保留原字节。
- 原 29 项和新增 5 项共 34 项通过。216 组旧构造和 112 组垂枝组合通过。组合测试覆盖构造与状态规则，真实 Java 编译另测 8 个示例和两个大型输入。独立 NBT 回读和 Lua 5.4 模拟检查写入次序、负坐标、多点已有方块保护、显式覆盖、珊瑚替代及确定性。
- TXT 同时限制 32,768 格、512 种状态、单状态 512 字节、96 段、每段 4,096 ASCII 字节和总长 400 KiB。压力样本中最大常量池计数 609，单项修改版 UTF-8 最长 4,096 字节，每个脚本 3 个生成类。另一个 32,768 格离散模型超过段数限制，默认导出被拒绝且未写出 TXT，单独导出完整 Schem 后回读一致。
- 这些上限服务于编译安全。实际客户端的粘贴容量、运行耗时、纹理、冻结和更新表现仍需实测。

## Fairy 复验

在解压后的 mc-realistic-trees 目录执行。常规测试需要 Python 3.10+、Pillow、jsonschema、Node.js 18+ 和 liblua5.4。真实编译复验还需 JDK 21、上述 Axiom 发布包及 Commons Lang 3.12.0。JAR 和 Java 运行时均不随包分发。

```sh
python -m unittest discover -s tests -v
python scripts/regress_willow.py
python scripts/verify_tree.py /path/to/compiler-fix-examples/weeping --require-lua
python tests/check_axiom.py /path/to/axiom.jar /path/to/commons-lang3-3.12.0.jar /path/to/compiler-fix-examples --baseline /path/to/willow-final-examples
```

将示例路径换成直接含八个目录的解压位置。未持有旧包时可省去 --baseline 和它的路径。指定目标 JRE 可追加 --runtime /path/to/java。常规校验不代替真实编译检查。预算、超限处理与单独导出 Schem 的命令见 references/export.md。
