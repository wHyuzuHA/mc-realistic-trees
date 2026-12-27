# 枝架与接缝复验

## 记录接头

先定主展枝、回枝和下垂位置。用局部坐标给出三维控制点，主干先入图，支枝从母枝上的点开始。每条木质路径先逐面跨格，沿路径记录相邻两格，再按实际材质截面选择保留面接或裁掉冗余角格。分叉共用锚点，两个不同枝段只在明确嫁接时加边。叶轴、冠层和刻意透空不自动建边。

下面的例子在 scripts 目录下运行。多个枝段共享同一个 joints 集合。旋转后需将每条边的两端同步转到世界坐标。

```python
from sections import limb, joint_graph, fit, gaps

frame, joints = {}, set()
for order, path in [
    (0, [(0,0,0), (0,4,0)]),
    (1, [(0,4,0), (3,5,0), (6,4,1)]),
    (2, [(3,5,0), (4,5,-1), (4,2,-1)]),
]:
    for p, s in limb(path, order, joints=joints):
        frame.setdefault(p, s)
joint_graph(frame, joints, rooted=True)
frame = fit(frame, joints=joints)
assert not gaps(frame, joints)
```

新的斜接模型保存 `sections=3`、`joints` 和可选 `joint_accents`。旧 FINAL RC 的 sections=2 保留面接模式，sections=1 与未传 joints 的独立调用仍按旧相邻面检查。斜接版本检查根部沿真实接头可达，面接用面积筛查、斜接用公共边线段并集筛查，任何未声明的近邻均不自动加入图。拒绝轴向超过一格、三轴只有孤立点、缺失或断开的路径；不是把全部 26 邻接当作连接。锁定骨架时保持旧接头、坐标和状态，不为通过检查移动锁定格；重采样若出现不再可达的未锁定冠层，去掉孤立分量。

对于未内置的树型，可将按真实树种建模后的稀疏模型交给同一简化器：`cells` 为坐标到 `(完整方块状态, role, order, branch_id)` 的映射，joints 是沿各条枝路径记录的面接列表，protected 是控制点、分叉、特别保留点。先用 fit 验证实际接头，再执行：

```python
from diagonal import simplify
from sections import joint_graph, gaps
cells, joints, removed = simplify(cells, joints, partial=non_full_blocks,
                                  decorations=decorations, protected=control_points)
frame = {p: v[0] for p, v in cells.items() if v[1] == 'skeleton'}
joint_graph(frame, joints, rooted=True, diagonal=True)
assert not gaps(frame, joints, diagonal=True)
```

这些函数仅支持手册列出的截面和状态；新材质组合先建立可信形状描述，不能把未知薄块当整格。生成后执行 stable_posts 与 audit、两种导出回读及真实视觉复核。避免只按斜率强套同一材料序列。

## 截面与留白

- `sections.boxes` 用 1/16 格坐标近似可见部分。对接面先做并集，再求两侧交集。接头至少重合 12/256 格²，这是离线筛查阈值。同高相反半砖的重合面积为零，垂直方向下格顶半和上格底半可以相接。优先翻半、改变朝向或采用局部过渡，避免用整块抹平转折。求解器不新增坐标。
- `diagonal_span` 对 XZ/XY/YZ 两轴斜接，逐个截面检查两个公共边界，再求剩余轴上重合区间并集，至少 4/16 格长；不接受同层上下相反半砖、跨高远离交界的半砖、居中细柱的虚假角接。严格边接比仅看投影更保守；不是物理承重模拟，也不保证各视角都显得连续。
- `diagonal.simplify` 在实际材料拟合后尝试压缩已声明的连续面接路径。只对非主干、非根脚、非控制点、非叉的冗余角格，检查两端截面后移除，必要时翻转半砖或调整已有直楼梯的上下半。不移除唯一叶材连接、目标边界或粗木关键节点，无需修改冠层及确定配置。不满足条件则保留原面接。不会把相邻独立木枝嫁接。可选的混合高度局部修饰使用相近色的薄活板门，必须同时贴合该接头两个端部，并标为 detail，不可替代结构接头；禁装饰或禁非整格则不生成。该实现是具体求解器策略；人工设计可按形态灵活选择同类其他构件。
- 沿垂梢上溯到分叉或弯折。短端可用单片活板门，长端按净空选细立柱，较长且有空间的上端可用墙柱收过渡。避免等距装饰。单半砖和持久叶旁按普通无横臂立柱近似。禁冻结时，遇到敏感邻块换稳定支撑或报错，尤其注意并排立柱。用 `policy.stable_posts(frame, cells, joints)` 在叶材确定后处理，再统一验收。
- `diameter_m × scale` 为格径。普通树约 1.05 格起考虑根肩，幼树约 1.55 格。无干径仅老龄非棕榈按短冠幅的 5.5% 估算。按枝架水平伸展选择主侧，用种子单独决定侧根变化，在可用边界内避开占格和留白。棕榈不套用根肩。不要因高度单独加粗。
- 支持整木、上下半砖、直楼梯四向和正倒、栅栏与墙、活板门、栅栏门、滴水石锥和堆肥桶的近似截面。未知骨架形状与转角楼梯拒绝。楼梯转角、墙栅邻接重算、滴水石偏移、纹理和区块重载仍需客户端确认。接头通过后继续看两面近景、冠内裸枝与整体留白。

## 活板门的落位

`seat_panel` 对照所有有意邻端，先试原状态和上下两层闭合板，再试四向打开的竖板。闭合薄片占 0–3 或 13–16，打开时靠 facing 反侧。横向碰到整木不能证明上方也碰到半砖。升降接头的修饰用 `accent_pair` 复验两端，每端至少 12/256 格²，误碰第三枝或只搭一端时舍去。薄片不参与证明斜接成立。植冠中的片状叶材不套用木质接缝检查。

自定义模型使用简化器后，记录变为 detail 的原骨架格到 joint_accents。先独立检查枝架，再检查每个修饰。若有锁定或旧数据不满足当前标准，请保留旧文件，标出冲突。垂枝构造借助 `taper_members` 额外收细立段和次级支撑，避开叉点、斜接和薄片座。其他横展或不对称树也能复用截面选型与薄片落位。

## 离线复验

使用 Python 3.10+、Pillow、jsonschema、Node 18+ 和系统 liblua5.4，在安装包目录运行。输出选空目录。测试会执行本地 Lua，仅用于可信资产。

```sh
python -m unittest discover -s tests -v
python scripts/regress_willow.py
python scripts/willow_examples.py output/willow
python scripts/section_examples.py output/joints
python scripts/diagonal_examples.py output/diagonal
python scripts/verify_tree.py output/joints/pendant --require-lua
python scripts/preview_tree.py output/joints/pendant/model.json output/joint.png --focus 6.5 7.5 3 7
```

默认对照使用上轮面接解与新版斜接解，同配置、控制点与视角。before / after 为双向近景，baseline / overview 为整株和裸架。另有一个合成接头试件。自动树型包括层冠、盆景、棕榈和垂枝。`diagonal.simplify` 亦可复用给其他树种自定义枝架。离线检查不替代真实游戏画面与邻块更新复验。

若需对照 diagonal RC，先用该版在同一空目录下生成 `python scripts/section_examples.py /tmp/old-trees` 和 `python scripts/diagonal_examples.py /tmp/old-trees/joints`。回到当前版本运行 `python scripts/willow_examples.py output/compare --baseline /tmp/old-trees`，即可得到旧版同镜头近景与新版的 seat_before.png、seat_after.png。两个垂枝目录分别演示允许和禁止冻结，属于同种子模式对照，没有旧版整树可比。

`regress_willow.py` 用公开的三个预设、种子 0–35 和冻结两态，核对控制点、实占尺寸、留白、冠层状态和接头图的基线摘要。另用 14 种子与三开关全组合测垂枝，轮换四向、尺寸和密度。该命令不导出文件，双格式验证另由 `willow_examples.py` 执行。
