# 标准转换页重构设计

## 背景

当前项目已经有标准转换页的基础功能，但页面结构较散，信息层级不稳定，和用户提供的目标样式有明显差距。现有前端已经具备数据集选择、格式识别、转换计划、试运行和批量转换能力，后端也已有对应基础接口，但接口返回字段仍偏底层，无法直接支撑目标页面里的摘要条、命令预览、推荐参数和最佳实践面板。

本次改造只覆盖“标准转换”页及其直接依赖的接口契约，不扩展到其它页面的统一重构。

## 目标

1. 把标准转换页改造成接近目标图的双栏工作台布局。
2. 保留现有真实工作流：选择数据集、识别格式、选择目标格式、风险确认、试运行、批量转换。
3. 让后端直接返回页面需要的摘要字段，减少前端拼接和猜测逻辑。
4. 保持现有项目的 React + FastAPI 架构，不引入新的状态管理框架或 UI 库。

## 不在范围内

1. 不做全站导航和所有页面的统一视觉重构。
2. 不新增异步任务队列、WebSocket 推送或数据库结构升级。
3. 不改造自定义转换页、质量页、模板页的主体布局。

## 用户体验设计

### 页面结构

标准转换页采用以下顺序：

1. 页头：面包屑、标题、说明文案、右上角轻量操作区。
2. 五步流程条：选择数据集、自动识别格式、选择目标格式、风险与参数确认、试运行/批量转换。
3. 状态摘要条：显示当前数据集、识别格式、任务类型、可行性、数据大小。
4. 主工作区两栏布局：
   左栏：
   数据集面板、目标格式卡片区、可行性与确认项、转换前预览。
   右栏：
   转换配置、Datumaro 命令预览、推荐参数、最佳实践建议。
5. 当试运行或批量转换已有结果时，在主工作区下方继续展示任务结果、输出结构、质量报告和转换后预览。

### 视觉方向

视觉上保持现有平台深色侧边栏和浅色工作区的方向，但把标准转换页内部改得更贴近截图：

1. 卡片更规整，间距更统一。
2. 步骤条改成横向 5 步卡片，而不是简单文本标签。
3. 状态摘要条改成紧凑 badge 行。
4. 目标格式区改成更明显的选择卡片，突出当前选中项。
5. 命令预览和推荐参数保留深色代码面板。

## 前端设计

### 组件边界

在 [src/App.tsx](C:/Users/83915/Documents/New%20project%202/src/App.tsx) 内，继续以 `StandardConversionPageV2` 为主入口，不拆大型新目录；但在同文件内整理出更清晰的局部组件：

1. `StandardConversionHeader`
2. `WorkflowSteps`
3. `ConversionStatusStrip`
4. `DatasetSelectionPanel`
5. `TargetFormatPanel`
6. `ConversionConfigPanel`
7. `CommandPreviewPanel`
8. `RecommendedOptionsPanel`
9. `BestPracticePanel`
10. `ConversionResultPanel`

如果当前文件改动后过于臃肿，允许把标准转换相关展示组件下沉到 `src/components/standard/`，但只在必要时执行。

### 前端状态流

页面状态保持现有思路，但做以下收敛：

1. `selectedDatasetId` 是主驱动状态。
2. `detectedFormat` 优先来自数据集记录，其次来自检测结果。
3. `conversionPlan` 是右栏配置、确认项、推荐参数和最佳实践的统一来源。
4. `preview task` 和 `batch task` 继续复用现有 `DatumaroTask` 结构，但增加页面展示所需字段。
5. 页面激活步骤由以下条件计算：
   未选数据集时为第 1 步。
   已选数据集但未识别为第 2 步。
   已识别但未选目标格式时为第 3 步。
   已生成计划且存在必选确认未确认时为第 4 步。
   已试运行或已发起批量转换时为第 5 步。

### 前端交互

1. 选择数据集后自动加载目录预览和样例图。
2. 当数据集未识别时，页面明确提示用户执行自动识别。
3. 选择目标格式后自动请求转换计划。
4. 若存在高风险或必选确认项，试运行按钮进入阻断态并显示原因。
5. 试运行成功后，用真实输出结果刷新“转换后预览”和输出结构。
6. 批量转换按钮沿用现有接口，但视觉上与试运行区分。

## 后端设计

### 现有接口复用

继续复用现有接口：

1. `/api/datasets`
2. `/api/datasets/{dataset_id}/preview`
3. `/api/datumaro/detect`
4. `/api/datumaro/plan`
5. `/api/datumaro/preview`
6. `/api/datumaro/convert`
7. `/api/datumaro/formats`

### 需要补充的契约

后端需要把页面直接需要的字段整理进计划响应和任务响应，而不是让前端自行从多个字段推断。

#### 转换计划响应新增或稳定字段

在 `/api/datumaro/plan` 返回的 `plan` 中保证有：

1. `sourceFormat`
2. `targetFormat`
3. `taskType`
4. `supportLevel`
5. `risks`
6. `confirmations`
7. `recommendedOptions`
8. `commandPreview`
9. `feasibilityLabel`
10. `feasibilityReason`
11. `statusBadges`
12. `bestPractices`

字段含义：

1. `commandPreview`：当前配置下推荐执行的 Datumaro 命令字符串。
2. `feasibilityLabel`：前端直接显示的“可执行 / 有风险 / 不推荐 / 不支持”。
3. `feasibilityReason`：可行性说明。
4. `statusBadges`：状态摘要条所需键值对数组，例如数据集、识别格式、任务类型、可行性、数据大小。
5. `bestPractices`：右栏“最佳实践建议”的展示项数组，每项包含标题和说明。

#### 任务响应新增或稳定字段

在 `/api/datumaro/preview` 和 `/api/datumaro/convert` 返回的 `task` 中保证有：

1. `sourceFormat`
2. `targetFormat`
3. `taskType`
4. `commandPreview`
5. `warnings`
6. `outputStructure`
7. `outputPreview`
8. `qualityReport`
9. `statusSummary`

其中 `statusSummary` 用于前端在任务结果区快速展示任务状态、输出路径、样本数量等摘要信息。

### 数据来源原则

1. 数据大小优先从数据集目录统计得到。
2. 最佳实践建议依据 `sourceFormat`、`targetFormat`、`taskType` 和风险项规则生成，不依赖外部服务。
3. 命令预览统一由后端生成，前端只展示。

## 错误处理

1. 当 Datumaro 未安装时，计划区显示不可执行，并保留命令预览和明确原因。
2. 当数据集目录不存在或预览失败时，左栏预览区显示错误态，不阻塞页面其它区域渲染。
3. 当试运行失败时，转换后预览区显示错误摘要，任务日志仍可查看。
4. 当前端配置与识别格式冲突时，以识别格式优先，并展示提醒。

## 测试设计

### 前端

在现有 Vitest 基础上补充：

1. 标准转换页渲染目标布局关键区块。
2. 选择数据集和目标格式后会请求计划并展示命令预览。
3. 存在未确认风险时试运行按钮被阻断。
4. 试运行成功后展示输出预览和输出结构。

### 后端

在 `backend/test_backend.py` 中补充：

1. `/api/datumaro/plan` 返回 `commandPreview`、`statusBadges`、`bestPractices`。
2. `/api/datumaro/preview` 和 `/api/datumaro/convert` 返回稳定的任务展示字段。
3. Datumaro 不可用时，计划和试运行返回明确失败语义。

## 实施顺序

1. 先补后端计划和任务返回字段，并写测试。
2. 再重构标准转换页布局和状态映射，并写前端测试。
3. 最后联调页面样式、按钮状态和预览区域。

## 验收标准

1. 标准转换页视觉结构接近用户提供的截图。
2. 页面不再依赖前端自行拼接命令预览和最佳实践文本。
3. 试运行和批量转换都能展示真实任务结果。
4. `npm test`、`python -m unittest backend.test_backend`、`npm run build` 通过。
