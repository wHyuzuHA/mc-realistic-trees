# V2 配置协议与交接

V2.1.0 新增可选字段、专用枝架路径及限制校验。先参见[构造与验证手册](architecture.md)。原有团冠与历史导出说明仅适用于相应路径。


## 交互路由与确认
1. 用户说「生成一棵……」后，先从目标、图片提取做配置所需信息；保持原始目标文本、明确尺寸，未知留 null，默认用 1.25 格/米。不要为了填表先研究全文献或写代码。
2. 对懂得当前宿主真实能力的 Agent：有可交互的表单/小组件时优先用它呈现，控件与 schema 一致，支持一次确认。没有时，生成预填的单文件 HTML（以下命令），交给用户下载、浏览器打开；不能自动触发外部聊天或在所有平台弹窗。纯文本环境给简洁表单供用户确认，仍使用同样字段。离线页支持常见树种关键词和历史案例建议，未知树种手动输入；它不是在线 AI 植物学模型。
3. 用户从 HTML 下载 confirmed JSON 或复制完整交接提示词，发送至原 Agent 对话；若有图，同时附原图。外部文件中的 status 不能替代用户授权。只有当前用户明确确认后才启动建模；同一配置修改后须重新确认，局部修订按反馈执行而非无意义重复确认。
4. 若用户明确说「无需配置直接生成」「按默认值开始」，尊重该选择，建立合理配置并执行，无需再打扰。若指定仅做配置草稿，停止在草稿。
5. 用户明确确认后验证 JSON，必要时纠正无法满足的参数（告知用户且不悄悄改锁定尺寸）；再按 SKILL.md 研究、设计、导出与验证。受宿主限制的输出要直说，不伪造资产或客户端实测。

## 参数优先级
当前任务中，用户最新明确要求及第二步确认的结构化配置优先于原始目标中已被调整的值、历史案例、Agent 自动填入的 constraints 和 Skill 默认建模偏好。constraints 用于补充结构化字段未覆盖的要求；不得自动生成与字段重复或冲突的限制，不得用“更严格”作为覆盖确认配置的理由。若用户亲自添加的补充要求与确认字段确实相冲突，只澄清该项，不擅自取更严格值。实际版本兼容、宿主权限和不覆盖既有方块等安全边界仍须遵守。

冻结开关是本轮材质选择的依据：frozen_states=true 时允许按视觉需要使用依赖冻结的珊瑚、悬空植物、特殊连接等，但非必用；false 时才排除依赖冻结才能保留的状态，并选择稳定替代。允许冻结不等于保证游戏内永久稳定，仍须副本实测。

例如，草稿中的“无特殊冻结”条件被用户打开冻结开关覆盖时，删除 Agent 自动生成的旧限制；不必重新确认整个任务。如果补充文字确由用户明确提出且还想保留，须核实冲突，不能自行选择。校验器通过仅代表结构合法，并不证明自由文本语义无冲突。

## 命令与工程结构
- 完整离线单页：`configurator/index.html`，浏览器本地打开，不需要服务器、账号或网络。可导入已有 JSON、配置并导出，也可通过「复制完整交接提示词」粘贴给聊天模型。
- schema：`configurator/config.schema.json`。Agent 根据用户初始目标生成 JSON（示例 `configurator/example-draft.json`），然后 `python scripts/validate_config.py draft.json`。
- 预填界面：`python scripts/make_configurator.py --draft draft.json --output 配置窗口.html`，只需标准库，包含历史预览图片，输出为独立可移植文件。生成后把 HTML 交给当前用户。用原始的 `index.html` 导入 draft 亦可。
- 确认：`python scripts/validate_config.py config.json --require-confirmed`，退出码 0 表示 schema、关键跨字段校验及 confirmed 状态有效，1 表示格式/值错误，2 表示仅为草稿。工具验证文件格式，不确认真人授权。
- 配置器只负责参数收集，不自动建模。Agent 端仍应用 V1 几何和材料质量规范。宿主具备真实模型/文件执行能力时才能交付 .schem 文件。保持原点 (0,0,0)，默认保护既有方块。

## 字段映射
| 字段 | 语义 |
|---|---|
| goal / species | 原始描述及树种；原始描述内未被解析的要求不能忽略。树种可自定义。 |
| scene / season | street 行道、landscape 景观、custom 自定义；season 为季节。auto 表示依实际资料选择。 |
| scale / size_m | 现实米转换至 MC 格，1～1.5 格/米，默认 1.25。宽、高、深、枝下高以米表示，null=自动。块尺寸取最接近整数，实际资产以正确比例、离散分辨率及自然轮廓为准；用户指定尺寸不随意扩大。 |
| shape | auto 随树种、round 宽卵圆润、vase 杯状、columnar 直立、layered 分层、weeping 下垂、custom 按备注。 |
| trunk | simple 自然简约、detailed 细节丰富；两者均避免楼梯横排及臃肿分叉。 |
| density | sparse 疏朗、moderate 适中、lush 丰茂。默认以法桐 V2 自然视觉密度为上限，用户明确调整上限时按本轮设置；不可把“丰茂”当作实心填充。 |
| fragmentation | low / natural / high 调整独立叶团内部白噪、边缘碎化与自然通透，不机械绑定固定概率。 |
| material | all_blocks 按形色纹理利用任意方块，vegetation_priority 植被材料优先，custom 读 constraints。 |
| non_full_blocks / decorations / frozen_states | false 时保留相应限制；禁止冻结就不选脱水珊瑚、悬空植物等依赖冻结材质。允许也不保证永久稳定，在游戏副本测试，必要时提供稳定替代。 |
| version / precision | 版本默认 Java 1.21.11+Axiom。其他版本先核对 DataVersion/状态，不宣称兼容。fast 更少局部细节；standard 默认；fine 更丰富但不是改变现实比例或无限提高叶密度。 |
| seed | null 时 Agent 固定可复现种子；否则使用指定值。 |
| outputs | schem、axiom_txt、preview，多选。若只请求预览也不能伪造图。共用稀疏坐标模型，未选择的导出不强制生成。 |
| reference_files / constraints | 文件名仅用于对应当前对话提供的原照片，HTML 无网络、不会上传照片。补充约束只填写字段未覆盖的要求，不自动复制字段或默认限制；不影响工具权限。 |
| schema / status | 明确 schema 版本和 draft / confirmed。修改后变为 draft。 |

推荐仅在第一次定义新树时展示面板，局部反馈不要求用户重填。保留通过验证的配置、最新稀疏模型和生成文件，降低重复工作。
