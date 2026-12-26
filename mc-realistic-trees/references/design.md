# 形态与材质手册

V2.1.0 新增可选字段、专用枝架路径及限制校验。先参见[构造与验证手册](architecture.md)。原有团冠与历史导出说明仅适用于相应路径。


## 令树像真实植物，而不是原版树
- 先从侧视/整株照片分析地上高度、冠幅、枝下净空、冠层收放趋势、枝条角度。树冠受修剪、年龄和季节影响，不用种的最大成年高度强套街道幼树。
- 用主枝路径的若干控制点生成六邻接或合理接触的离散骨架。在分叉处把主枝/次枝分配不同粗细等级。减轻节点重叠，必要时用半砖、栅栏和竖向活板门让枝梢变细。整块树干不是必需；墙或栅栏甚至可单独作细长树干。厚度与纹理比材质名称重要。
- 多个有轻微偏移和不同半径的椭球叶团只是候选域，不是最终实心体。遍历候选，按到中心的归一化距离 q 赋予保留率；例如内层 0.75、边层 0.50 是可调起点，不是通用硬指标。使用固定随机种子、按坐标排序遍历；重叠域取最大或联合轮廓后一次独立抽样，避免每次叠加把洞填满。清理不合理孤岛，但不要因连通约束消除所有自然小洞和碎叶。视觉密度还取决于部分方块的实际形状，不比较不同树的单一占据率。
- 调整顺序：识别大轮廓→枝架→叶团物理范围/数量→密度→颜色和点缀。不要因为叶量小就单纯填实内部。
- 可复用状态例（Java 1.21.11，按实际连接改动；须确认使用版本）：
  - `minecraft:oak_leaves[distance=7,persistent=true,waterlogged=false]`：固定叶状态。
  - `minecraft:mud_brick_wall[east=low,north=none,south=none,up=true,waterlogged=false,west=none]`：褐色细粗枝。墙有方向和中心柱。
  - `minecraft:spruce_slab[type=top,waterlogged=false]`：压薄横向枝段；避免多格水平平台。
  - `minecraft:spruce_trapdoor[facing=east,half=bottom,open=true,powered=false,waterlogged=false]`：竖置薄枝或树皮细节，留意实际位置。
  - `minecraft:spruce_fence[east=true,north=false,south=false,waterlogged=false,west=true]`：薄横枝；栅栏的连接方向须按邻接设计。
  - `minecraft:yellow_candle[candles=1,lit=false,waterlogged=false]`：少量金色细叶/花果；不要点燃。
  - `minecraft:horn_coral[waterlogged=false]`、`minecraft:horn_coral_fan[waterlogged=false]`：金黄细枝冠可实验用；需要冻结，不是稳定的陆生植物。避免引入真实水；离线状态合法不等于客户端持续存在。
- 普通方块和特殊植物可随树种组合；不要强制每棵树用所有材料。花树的花应沿枝梢自然成小簇，不能当整棵树的随机五彩噪声。非绿色季相优先细碎、适色形状；避免大块黄羊毛、海绵、染色玻璃盖住枝架。选择实际可见纹理和相近色；光照、生物群系、材质包可能改变结果。

## 三种经过迭代的参考
这些尺寸是代表性树的设计值，不是真实个体测绘。实例使用默认 1.25 格/米。
- 香樟 V4，19 幅×18 高×17 深，566 格：圆润宽阔但不实心、25 组叶团，303 格整叶、85 个细节。暖灰褐枝干以泥砖墙、半砖、栅栏及木材形成渐细分枝。避免云杉叶浓重蓝绿成片。实测观感曾获认可。
- 二球悬铃木 V2，25×21×21，821 格：三主枝杯状分叉、浅灰褐斑驳树皮，514 整格叶、90 细节。相对于较稀初版扩大冠量，用户认可其自然丰茂度。它是本套默认风格参考的密度上限（用户明确调整时以本轮要求为准），其他树可更碎，不是所有树种的规定占据率。
- 银杏 V3，17×22×15，698 格：直立中央主轴、层间扇状叶团；150 枝干、548 冠层，361 黄色珊瑚及扇。V2 的实测截图可见鲜黄色碎叶；V3 只改中部 13 个楼梯为半砖/活板门/栅栏，保留全部叶部坐标。V3 已离线验证，尚未获游戏确认。不能用该案例推断珊瑚状态在所有服务器永久有效。

用户照片等私有资料不在分享包中。每个案例可查看生成模型和几何预览，仅为参考样式，不是现实拍摄图。

## 资料入口
- 上海市绿化和市容管理局 https://lhsr.sh.gov.cn/shhx/20231122/c7281e7cfb3b4bffa3161034ff265328.html
- 北卡州立大学 Extension 的悬铃木介绍 https://plants.ces.ncsu.edu/plants/platanus-x-acerifolia/
- Axiom Script Brush https://axiomdocs.moulberry.com/tools/painting/scriptbrush.html
- Axiom No Updates https://axiomdocs.moulberry.com/contextmenu/capabilities/noupdates.html
- Axiom Force Place https://axiomdocs.moulberry.com/contextmenu/capabilities/forceplace.html
- Sponge schematic v2 https://github.com/SpongePowered/Schematic-Specification/blob/master/versions/schematic-2.md
