# V2.1.1 枝架与冠层

## 从配置到生成

在 Skill 目录使用 Python 3.10+。JSON 保留 mc-realistic-trees/v2 协议。预览需要 Pillow，Lua 模拟需要系统 liblua5.4。用全新的输出目录，防止同一棵树残留多份脚本。

```sh
python scripts/validate_config.py assets/studies/tiered/config.json --require-confirmed
python scripts/generate.py assets/studies/tiered/config.json output/redwood
python scripts/verify_tree.py output/redwood --require-lua
```

另两个预设目录为 bonsai、palm。上述示例已含确认数据。处理用户任务仍以本轮用户授权为准。generate.py 先在临时目录导出并验证两种格式，再按 outputs 复制所选文件及 model.json。最后一条命令要求输出目录中有两种格式。只验证本地可信脚本，验证器会运行 Lua。缺少动态库时默认只验证 NBT 并注明跳过 Lua，发布检查必须加 --require-lua。

## 参数语义

- architecture 自动匹配水杉、迎客松和枣椰等预设名。新树种先根据整株参考判断是否适合这三个原型。自然 natural、开展 spreading 沿用香樟与法桐的分枝叶团流程。扇形 fan、垂枝 weeping、custom 由 Agent 专门设计。专用 CLI 对这些类型明确返回错误。
- region、cultivation 供 Agent 根据地域、风向与修剪背景取证。不能仅凭地名切换树种。maturity 调整边缘占据概率。shape、precision、目标文字、参考图与约束由 Agent 在生成前后落实，CLI 不解析自然语言或图像。若季相或配色超出预设，先定制树种材质再验收。水杉 auto 使用秋色，其他两种为绿色。material=custom 需专门建模。
- 尺寸按世界 X/Y/Z，朝南时局部正 X 为右。view 按 90° 旋转，东西向同步变换局部宽深。尺寸是包络上限，格点取整可能导致实占小于目标。比较 target_size 和 actual_size，锁定尺寸不符必须调整。最小宽深各 7、高 10，至少 5 格冠部。空尺寸按内置示范比例换算，实际任务应优先填入有依据的尺寸。空 seed 保存为实际 21001。区分 0 和空。
- bias 正值偏右，盆景主要调整高台及次台横向位置。taper 控制主轴收细切换，trunk 影响默认值。voids 控制枝层、主展枝上方或叶轴之间的避让区域，0 关闭。reserved 只记录被排除的候选空格。先画骨架，留白只约束其余冠材，不能为了补密度回填。density、fragmentation 调整局部抽样。geometry 为 plates 薄片或 foliage 叶材策略，auto 按季相与材质偏好选择。植物优先可保留异材支撑。
- tiered 用 tiers 层数、twist 层间旋角、lift 末端抬升。主轴从木块向墙、栅栏过渡。近轴短托枝用半砖，外侧枝梢和二级杈按叶面处理，秋色薄片优先使用打开的栅栏门与活板门。观察干线是否可辨、是否连续重复圆盘。
- bonsai 用 reach 主展占比、bend 弯曲、pads 冠台数、thickness 垂直候选厚度。折干建立长短枝和高低台，先用叶片包覆远端细枝，再对边缘碎化。检查主要观赏面、长枝和回枝间的留白。只生成树体，无盆器地景。
- palm 用 neck 冠颈比例或 clear_trunk 枝下高，两者择一。fronds 控制叶轴数，peak 指弧线峰位，drop 控制下垂。绿色叶轴属于冠层。裸枝预览仅显示干与冠颈。允许非整格时，冠颈用堆肥桶衔接栅栏门。允许冻结时使用交替粗细的向上滴水石锥，禁冻结时换成深色橡木和云杉木栅栏。关闭装饰不会移除主干。检查俯视扇区、长干及下垂末梢。
- locks 可选 skeleton、canopy、detail。附加 --previous 旧目录/model.json，精确保留该模块坐标和状态。仅支持同构造、同枝段控制点的 V2.1 模型。碰撞、断连、旧状态违反本轮开关都会拒绝生成。历史无角色模型保留旧建模流程，先人工标注，切勿盲猜。

## 状态与验收

每格由 blocks 和 roles 通过坐标关联。roles 后三项为模块、功能级别、所属枝段 ID。branches 记录折线控制点、父级、级别。wood 仅收录承重枝架与冠颈。方向、截面取自方块 ID 和完整属性。全部枝架均检查六面邻接，棕榈叶轴允许边角相邻，整株检查 26 邻接，以免沿斜线强行补出厚块。格点相邻不保证游戏模型相接。

1. non_full_blocks=false 屏蔽非整格，decorations=false 去除附加装饰，均独立于冻结。frozen_states=true 只表示允许特殊状态。当前示例可能有节状滴水石锥、悬空蜡烛、蕨、倾斜垂滴叶及邻接敏感的墙栅。risks 按方块或 junction 统计。false 在双导出前换为持久叶材、常规活板门或实木连接。禁用冻结并非禁止薄片。旧模型附有限制却无角色证明时，通用导出器拒绝直接重新导出。旧静态文件不会自动改变。
2. scripts/states-4671.json 是从 [mcmeta 1.21.11-summary](https://github.com/misode/mcmeta/blob/1.21.11-summary/blocks/data.json) 提取的有限方块属性与默认值。新增材质先核对目标版本属性、支撑、流体、邻接、计划刻、形状及预览，再显式扩充 policy.py 和测试。未知状态拒绝。离线表不等同客户端注册表。
3. TXT 点击树干正下方地面，默认保护非空气格。保护导致树体缺件时更换空地。schem 导入时由粘贴工具控制遮罩，先预览，设置忽略空气且仅写入空气。勿默认改变世界设置。
4. 在副本比对正侧与俯视、旋转、裸枝和配色。检查普通放置、Tinker、Force Place、No Updates 的实际需要，触发邻块变化、区块重载、重进和服务器同步。未验证前标明风险。常规替代仍可能有叶距、邻接和纹理变化。每棵树只交一份所选 TXT。

## 双视角检查

在 Skill 目录运行以下命令。对照时沿用相同的种子、尺寸、视角和起算高度，使用同一份预览脚本读取两个版本的模型。

```sh
python scripts/preview_tree.py assets/studies/tiered/run/model.json output/tiered.png --crown-y 4
python scripts/preview_tree.py assets/studies/bonsai/run/model.json output/bonsai.png --crown-y 3
python scripts/preview_tree.py assets/studies/palm/run/model.json output/palm.png --crown-y 19
```

冠内裸枝率按 38° / 128° 两次绘制分别统计。在指定 Y 及以上，计算可见骨架像素占冠区全部可见树体像素的比例。排除背景、地面、低于起算高度的部分。旧版标为骨架的绿色叶块也按叶面计。预览近似方块包围盒，未模拟贴图透明像素、实际光照及方块更新。阈值仅适用于本批固定示例。侧看主轴收分、冠台空隙和棕榈的冠颈过渡，防止为降低数值而填实冠层。
