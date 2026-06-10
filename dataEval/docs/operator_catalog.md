# 当前算子总览与详细说明

本文档汇总 dataEval 当前已接入的全部 **30 个检测算子**，用于说明每个算子的功能、计算逻辑、输入输出结构和代码位置。

文档目标：

1. 便于团队交接和跨设备继续开发；
2. 便于前端展示、后端评分、调研文档三者保持一致；
3. 便于后续继续扩展更高阶算子时，沿用现有结构。

---

## 1. 通用输入输出结构

### 1.1 通用输入：`DatasetManifest`

所有算子都会接收一个数据集清单对象 `manifest: DatasetManifest`，其结构定义在：

- [dataeval/core/models.py](/Users/cici/code/dataEval/dataeval/core/models.py:6)

字段如下：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `dataset_id` | `str` | 数据集编号 |
| `name` | `str` | 数据集名称 |
| `dataset_type` | `str` | 数据集类型 |
| `domain` | `str` | 数据集领域 |
| `files` | `list[dict[str, Any]]` | 文件列表 |
| `documentation` | `dict[str, Any]` | 说明文档信息 |
| `schema` | `dict[str, Any]` | Schema 结构信息 |
| `labels` | `dict[str, Any]` | 标签/标注信息 |
| `expectations` | `dict[str, Any]` | 规则阈值与期望配置 |

### 1.2 通用输入：`profile`

所有算子还会接收一个运行画像对象 `profile: dict[str, Any]`。它通常由数据集解析、统计汇总、抽样扫描等步骤生成。

常见字段包括：

| 字段 | 含义 |
| --- | --- |
| `files` | 逐文件扫描结果，通常包含 `path`、`readable`、`fields`、`error` 等 |
| `sample_count` | 样本总数 |
| `expected_fields` | 预期字段列表 |
| `required_fields` | 必填字段列表 |
| `missing_by_field` | 各字段缺失数量 |
| `non_empty_by_field` | 各字段非空数量 |
| `unique_by_field` | 各字段唯一值数量 |
| `rows_for_analysis` | 抽样行数据，用于文本扫描和规则命中 |
| `label_field` | 标签字段名 |
| `label_counts` | 标签类别分布 |
| `invalid_labels` | 非法标签列表 |
| `duplicate_rows` | 完全重复样本数 |
| `duplicate_rate` | 完全重复率 |
| `text_token_count` | 文本 Token 总数 |
| `unique_text_token_count` | 文本唯一 Token 数 |
| `timestamp_min` / `timestamp_max` | 时间字段最小/最大值 |
| `average_text_token_count` | 平均文本 Token 数 |
| `average_text_length` | 平均文本长度 |
| `type_violations` | 类型违规明细 |

### 1.3 通用输出：`OperatorResult`

每个算子最终都会返回 `OperatorResult`，结构定义在：

- [dataeval/core/models.py](/Users/cici/code/dataEval/dataeval/core/models.py:16)

字段如下：

| 字段 | 含义 |
| --- | --- |
| `operator_id` | 算子 ID |
| `operator_name` | 算子名称 |
| `metric_id` | 指标 ID |
| `metric_name` | 指标名称 |
| `dimension_id` | 大类 ID |
| `dimension_name` | 大类名称 |
| `status` | 运行状态 |
| `raw_values` | 原始检测值 |
| `score` | 0-100 分 |
| `risk_level` | 风险等级 |
| `evidence` | 证据说明 |
| `sample_issues` | 问题样本 |
| `confidence` | 置信度 |
| `recommendations` | 改进建议 |

### 1.4 评分与证据的总体习惯

当前算子实现大多遵循这个逻辑：

1. 先从 `manifest` 和 `profile` 中取必要字段；
2. 计算原始比例、计数或代理指标；
3. 按阈值或归一化规则得到 `score`；
4. 生成 `raw_values`、`evidence`、`sample_issues`、`recommendations`；
5. 使用统一的 `build_result()` 封装输出。

`build_result()` 的实现位于：

- [dataeval/operators/helpers.py](/Users/cici/code/dataEval/dataeval/operators/helpers.py:8)

---

## 2. 3 大类、17 项指标、30 个算子总览

| 大类 | 指标 | 算子数 | 当前算子 |
| --- | --- | ---: | --- |
| 说明文档指标 | 基本信息完整性 | 1 | 基本信息字段清单检查算子 |
| 说明文档指标 | 内容特征完整性 | 1 | 内容特征字段清单检查算子 |
| 说明文档指标 | 建设过程完整性 | 1 | 建设过程字段清单检查算子 |
| 说明文档指标 | 应用说明完整性 | 1 | 应用说明字段清单检查算子 |
| 数据质量指标 | 格式规范性 | 2 | 文件可读性与 Schema 一致性检查算子；Schema 字段类型一致率检查算子 |
| 数据质量指标 | 安全规范性 | 2 | 敏感内容与隐私泄露规则检查算子；敏感属性字段暴露检查算子 |
| 数据质量指标 | 标注规范性 | 2 | 标签覆盖率与枚举值规范检查算子；标注规范说明完整性检查算子 |
| 数据质量指标 | 结构完整性 | 3 | 必填字段缺失率检查算子；全字段完整率检查算子；常值字段比例检查算子 |
| 数据质量指标 | 内容真实性 | 1 | 来源说明与样本标识可追溯检查算子 |
| 数据质量指标 | 内容一致性 | 1 | 标签与文本描述一致性规则检查算子 |
| 数据质量指标 | 类型一致性 | 1 | 领域关键词与数据集类型一致性检查算子 |
| 数据质量指标 | 内容干净性 | 4 | 完全重复样本率检查算子；空白文本与异常短文本检查算子；近似重复文本检查算子；文本信息熵检查算子 |
| 模型应用指标 | 内容多样性 | 2 | 类别覆盖率与分布熵检查算子；文本词汇多样性检查算子 |
| 模型应用指标 | 规模完整性 | 3 | 样本规模门槛检查算子；Token 规模门槛检查算子；类别长尾分布检查算子 |
| 模型应用指标 | 内容时效性 | 2 | 最新数据时间窗口检查算子；时间覆盖跨度检查算子 |
| 模型应用指标 | 标注准确性 | 1 | 关键标注要素完整性代理检查算子 |
| 模型应用指标 | 模型适配性 | 2 | 训练可用性与任务适配代理检查算子；文本长度适配性检查算子 |

---

## 3. 说明文档指标

### 3.1 DOC-001 基本信息完整性

- **算子名称**：基本信息字段清单检查算子
- **算子 ID**：`DOC-001-OP-001`
- **指标**：基本信息完整性
- **大类**：说明文档指标
- **代码位置**：
  - [dataeval/operators/documentation/completeness.py](/Users/cici/code/dataEval/dataeval/operators/documentation/completeness.py:47)

#### 算子内容

检查数据集说明文档中的“基本信息”部分是否填写完整，重点关注数据集规模、格式规范、文件结构、访问渠道、技术支持方式等必备信息。

#### 计算方式

1. 从 `manifest.documentation["basic_info"]` 中读取已填写内容；
2. 通过 `get_operator_config("documentation", "required_items", "basic_info")` 读取该部分要求填写的条目；
3. 逐项判断是否存在且非空；
4. 统计：
   - 已填写项数
   - 缺失项数
   - 已填写数量 / 总项数
5. 以已填写比例映射为 0-100 分；
6. 生成缺失项问题样本和补充建议。

#### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.basic_info` | 基本信息说明内容 | `dict[str, Any]` |
| `required_items.basic_info` | 必填字段定义 | `dict[str, str]` |

#### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 已填写项、缺失项、已填写数量、总项数 | `dict[str, Any]` |
| `score` | 完整度得分 | `float` |
| `sample_issues` | 缺失项列表 | `list[dict[str, Any]]` |
| `confidence` | 置信度 | `0.85` |

### 3.2 DOC-002 内容特征完整性

- **算子名称**：内容特征字段清单检查算子
- **算子 ID**：`DOC-002-OP-001`
- **指标**：内容特征完整性
- **大类**：说明文档指标
- **代码位置**：
  - [dataeval/operators/documentation/completeness.py](/Users/cici/code/dataEval/dataeval/operators/documentation/completeness.py:55)

#### 算子内容

检查说明文档中的“内容特征”部分是否完整，重点关注模态类型、数据分布情况、标签类别统计、样本示例、局限性说明等。

#### 计算方式

与 DOC-001 同属清单式评分：

1. 读取 `manifest.documentation["content_features"]`；
2. 读取必填项配置；
3. 统计已填写/缺失；
4. 以填写比例作为得分依据；
5. 输出缺失项和建议。

#### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.content_features` | 内容特征说明 | `dict[str, Any]` |
| `required_items.content_features` | 必填字段定义 | `dict[str, str]` |

#### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 已填写项、缺失项、已填写数量、总项数 | `dict[str, Any]` |
| `score` | 完整度得分 | `float` |
| `sample_issues` | 缺失项列表 | `list[dict[str, Any]]` |

### 3.3 DOC-003 建设过程完整性

- **算子名称**：建设过程字段清单检查算子
- **算子 ID**：`DOC-003-OP-001`
- **指标**：建设过程完整性
- **大类**：说明文档指标
- **代码位置**：
  - [dataeval/operators/documentation/completeness.py](/Users/cici/code/dataEval/dataeval/operators/documentation/completeness.py:63)

#### 算子内容

检查说明文档中的“建设过程”部分是否完整，重点关注数据来源、采集方法、加工处理流程、标注规范、版本控制等。

#### 计算方式

1. 读取 `manifest.documentation["construction_process"]`；
2. 对照该部分必填条目；
3. 计算填写比例；
4. 输出缺失项及建议。

#### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.construction_process` | 建设过程说明 | `dict[str, Any]` |
| `required_items.construction_process` | 必填字段定义 | `dict[str, str]` |

#### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 已填写项、缺失项、已填写数量、总项数 | `dict[str, Any]` |
| `score` | 完整度得分 | `float` |
| `sample_issues` | 缺失项列表 | `list[dict[str, Any]]` |

### 3.4 DOC-004 应用说明完整性

- **算子名称**：应用说明字段清单检查算子
- **算子 ID**：`DOC-004-OP-001`
- **指标**：应用说明完整性
- **大类**：说明文档指标
- **代码位置**：
  - [dataeval/operators/documentation/completeness.py](/Users/cici/code/dataEval/dataeval/operators/documentation/completeness.py:71)

#### 算子内容

检查说明文档中的“应用说明”部分是否完整，重点关注使用许可、目标应用场景、评估方法、基准测试结果、典型应用案例等。

#### 计算方式

1. 读取 `manifest.documentation["application_instruction"]`；
2. 对照配置清单逐项检查；
3. 统计填写率并映射为得分；
4. 输出缺失项和改进建议。

#### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.application_instruction` | 应用说明内容 | `dict[str, Any]` |
| `required_items.application_instruction` | 必填字段定义 | `dict[str, str]` |

#### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 已填写项、缺失项、已填写数量、总项数 | `dict[str, Any]` |
| `score` | 完整度得分 | `float` |
| `sample_issues` | 缺失项列表 | `list[dict[str, Any]]` |

---

## 4. 数据质量指标

### 4.1 DQ-005 格式规范性

#### 4.1.1 文件可读性与 Schema 一致性检查算子

- **算子名称**：文件可读性与 Schema 一致性检查算子
- **算子 ID**：`DQ-005-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/format_compliance.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/format_compliance.py:11)

##### 算子内容

判断数据文件是否可正常读取，以及文件字段是否与预期 Schema 保持一致。

##### 计算方式

1. 遍历 `profile["files"]`；
2. 统计可读取文件数；
3. 读取 `profile["expected_fields"]` 作为目标字段集合；
4. 判断每个文件的 `fields` 是否覆盖目标字段；
5. 将文件可读率与 Schema 匹配率求平均后映射为得分；
6. 收集不可读文件、字段不匹配文件作为问题样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.files` | 文件扫描明细 | `list[dict[str, Any]]` |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 可读取文件数、文件总数、Schema 匹配文件数 | `dict[str, Any]` |
| `score` | 格式规范性得分 | `float` |
| `sample_issues` | 不可读或字段不匹配的文件 | `list[dict[str, Any]]` |

#### 4.1.2 Schema 字段类型一致率检查算子

- **算子名称**：Schema 字段类型一致率检查算子
- **算子 ID**：`DQ-005-OP-002`
- **代码位置**：
  - [dataeval/operators/data_quality/format_compliance.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/format_compliance.py:48)

##### 算子内容

检查字段值是否满足 Schema 预期类型，重点统计类型违规单元格数量和违规率。

##### 计算方式

1. 读取 `profile["sample_count"]`、`profile["expected_fields"]` 和 `profile["type_violations"]`；
2. 计算检查单元格总数 = `样本数 × 预期字段数`；
3. 计算违规率 = `违规单元格数 / 检查单元格总数`；
4. 按“违规率越低得分越高”的方式转换为 0-100 分；
5. 输出前 20 个类型违规样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.sample_count` | 样本数 | `int` |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |
| `profile.type_violations` | 类型违规明细 | `list[dict[str, Any]]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 类型违规单元格数、检查单元格总数、类型违规率 | `dict[str, Any]` |
| `score` | 类型一致率得分 | `float` |
| `sample_issues` | 违规样本 | `list[dict[str, Any]]` |

### 4.2 DQ-006 安全规范性

#### 4.2.1 敏感内容与隐私泄露规则检查算子

- **算子名称**：敏感内容与隐私泄露规则检查算子
- **算子 ID**：`DQ-006-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/safety.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/safety.py:19)

##### 算子内容

在抽样样本中扫描敏感词、隐私字段和典型 PII 模式，例如手机号、身份证号等，判断数据是否存在安全合规风险。

##### 计算方式

1. 从 `manifest.expectations` 中获取风险词列表；
2. 遍历 `profile["rows_for_analysis"]`；
3. 将每行文本拼接后，匹配：
   - 风险词；
   - 手机号正则；
   - 身份证号正则；
4. 统计命中风险样本数；
5. 风险样本占比越高，得分越低；
6. 输出命中的行号、风险词和隐私模式。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.expectations.risk_terms` | 风险词列表 | `list[str]` |
| `profile.rows_for_analysis` | 抽样行数据 | `list[dict[str, Any]]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 命中风险样本数、抽检样本数、风险样本占比 | `dict[str, Any]` |
| `score` | 安全规范性得分 | `float` |
| `sample_issues` | 风险命中样本 | `list[dict[str, Any]]` |

#### 4.2.2 敏感属性字段暴露检查算子

- **算子名称**：敏感属性字段暴露检查算子
- **算子 ID**：`DQ-006-OP-002`
- **代码位置**：
  - [dataeval/operators/data_quality/safety.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/safety.py:68)

##### 算子内容

检查 Schema 或清单字段中是否包含敏感属性，例如身份证、手机号、住址、姓名、银行卡等，并统计其暴露比例。

##### 计算方式

1. 读取 `manifest.expectations["sensitive_fields"]`；
2. 读取默认敏感字段关键词；
3. 在 `profile["expected_fields"]` 中逐字段匹配；
4. 计算敏感字段占比；
5. 占比越高，得分越低；
6. 输出敏感字段及其填充率。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.expectations.sensitive_fields` | 显式敏感字段配置 | `list[str]` |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |
| `profile.non_empty_by_field` | 各字段非空数量 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 敏感属性字段、敏感字段比例 | `dict[str, Any]` |
| `score` | 安全规范性得分 | `float` |
| `sample_issues` | 暴露字段列表 | `list[dict[str, Any]]` |

### 4.3 DQ-007 标注规范性

#### 4.3.1 标签覆盖率与枚举值规范检查算子

- **算子名称**：标签覆盖率与枚举值规范检查算子
- **算子 ID**：`DQ-007-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/annotation_compliance.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/annotation_compliance.py:12)

##### 算子内容

检查样本是否具备标签、标签是否都在允许枚举内、标签覆盖率是否达到要求。

##### 计算方式

1. 读取 `profile["label_field"]`、`profile["sample_count"]`、`profile["label_counts"]`、`profile["invalid_labels"]`；
2. 计算标注覆盖率 = 已标注样本数 / 样本总数；
3. 计算标签规范率 = 1 - 非法标签数 / 已标注样本数；
4. 将覆盖率与规范率取平均得到得分；
5. 输出标签字段、覆盖率、规范率和非法标签样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.label_field` | 标签字段 | `str \| None` |
| `profile.label_counts` | 标签计数 | `dict[str, int]` |
| `profile.invalid_labels` | 非法标签样本 | `list[dict[str, Any]]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 标签字段、已标注样本数、样本总数、标注覆盖率、非法标签数、标签规范率 | `dict[str, Any]` |
| `score` | 标注规范性得分 | `float` |
| `sample_issues` | 非法标签样本 | `list[dict[str, Any]]` |

#### 4.3.2 标注规范说明完整性检查算子

- **算子名称**：标注规范说明完整性检查算子
- **算子 ID**：`DQ-007-OP-002`
- **代码位置**：
  - [dataeval/operators/data_quality/annotation_compliance.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/annotation_compliance.py:60)

##### 算子内容

检查建设过程文档中是否写清标注规则、加工处理流程，以及标签类别清单是否完整。

##### 计算方式

1. 从 `manifest.documentation["construction_process"]` 中读取标注规范和处理流程；
2. 检查是否存在 `annotation_rules` 和 `processing_flow`；
3. 检查 `manifest.labels["classes"]` 是否配置；
4. 将文档完整性与类别清单配置状态取平均；
5. 输出缺失项。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.construction_process` | 建设过程说明 | `dict[str, Any]` |
| `manifest.labels.classes` | 标签类别清单 | `list[str]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 已填写标注规范项、缺失标注规范项、标签类别数 | `dict[str, Any]` |
| `score` | 标注规范性得分 | `float` |
| `sample_issues` | 缺失项列表 | `list[dict[str, Any]]` |

### 4.4 DQ-008 结构完整性

#### 4.4.1 必填字段缺失率检查算子

- **算子名称**：必填字段缺失率检查算子
- **算子 ID**：`DQ-008-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/structural_completeness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/structural_completeness.py:11)

##### 算子内容

检查必填字段是否缺失，重点用于判断数据主体结构是否完整。

##### 计算方式

1. 读取 `profile["sample_count"]` 和 `profile["required_fields"]`；
2. 根据每个必填字段的缺失数量汇总总缺失单元格数；
3. 缺失率 = 缺失单元格数 / 必填单元格总数；
4. 缺失率越低得分越高；
5. 输出缺失行样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.sample_count` | 样本数 | `int` |
| `profile.required_fields` | 必填字段列表 | `list[str]` |
| `profile.missing_by_field` | 字段缺失统计 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 必填缺失单元格数、必填单元格总数、缺失率 | `dict[str, Any]` |
| `score` | 结构完整性得分 | `float` |
| `sample_issues` | 缺失行样本 | `list[dict[str, Any]]` |

#### 4.4.2 全字段完整率检查算子

- **算子名称**：全字段完整率检查算子
- **算子 ID**：`DQ-008-OP-002`
- **代码位置**：
  - [dataeval/operators/data_quality/structural_completeness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/structural_completeness.py:40)

##### 算子内容

检查所有预期字段的缺失情况，用于判断整体结构是否完整。

##### 计算方式

1. 读取 `profile["expected_fields"]`；
2. 汇总这些字段在样本中的缺失数量；
3. 计算全字段缺失率；
4. 输出缺失字段的统计明细；
5. 将缺失率映射为得分。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |
| `profile.missing_by_field` | 字段缺失统计 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 缺失单元格数、检查单元格总数、全字段缺失率 | `dict[str, Any]` |
| `score` | 全字段完整率得分 | `float` |
| `sample_issues` | 缺失字段统计 | `list[dict[str, Any]]` |

#### 4.4.3 常值字段比例检查算子

- **算子名称**：常值字段比例检查算子
- **算子 ID**：`DQ-008-OP-003`
- **代码位置**：
  - [dataeval/operators/data_quality/structural_completeness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/structural_completeness.py:74)

##### 算子内容

识别几乎没有变化的常值字段，帮助发现冗余字段、采集异常字段或无效字段。

##### 计算方式

1. 遍历 `profile["expected_fields"]`；
2. 对于每个字段，读取非空数量与唯一值数量；
3. 若非空数量等于样本数且唯一值数小于等于 1，则视为常值字段；
4. 常值字段比例 = 常值字段数 / 字段总数；
5. 比例越高，得分越低；
6. 输出常值字段样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |
| `profile.non_empty_by_field` | 非空数量 | `dict[str, int]` |
| `profile.unique_by_field` | 唯一值数量 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 常值字段数、字段总数、常值字段比例 | `dict[str, Any]` |
| `score` | 结构完整性得分 | `float` |
| `sample_issues` | 常值字段样本 | `list[dict[str, Any]]` |

### 4.5 DQ-009 内容真实性

#### 来源说明与样本标识可追溯检查算子

- **算子名称**：来源说明与样本标识可追溯检查算子
- **算子 ID**：`DQ-009-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/authenticity.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/authenticity.py:11)

##### 算子内容

判断数据集来源是否说明清楚，采集方法是否完整，以及样本是否具有稳定、唯一、可追溯的标识。

##### 计算方式

1. 从 `manifest.documentation["construction_process"]` 中读取 `source` 和 `collection_method`；
2. 获取样本标识字段：
   - 优先使用 `manifest.expectations["id_field"]`
   - 若未配置，则自动从字段名中推断；
3. 检查该字段的非空率和唯一率；
4. 将“来源说明完整度、标识完整率、标识唯一率”三项平均；
5. 输出来源说明、标识字段、完整率与唯一率。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.documentation.construction_process.source` | 数据来源说明 | `str` |
| `manifest.documentation.construction_process.collection_method` | 采集方法说明 | `str` |
| `manifest.expectations.id_field` | 样本标识字段 | `str \| None` |
| `profile.expected_fields` | 预期字段列表 | `list[str]` |
| `profile.non_empty_by_field` | 非空统计 | `dict[str, int]` |
| `profile.unique_by_field` | 唯一值统计 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 数据来源说明、采集方法说明、样本标识字段、标识完整率、标识唯一率 | `dict[str, Any]` |
| `score` | 内容真实性得分 | `float` |
| `sample_issues` | 追溯性问题样本 | `list[dict[str, Any]]` |

### 4.6 DQ-010 内容一致性

#### 标签与文本描述一致性规则检查算子

- **算子名称**：标签与文本描述一致性规则检查算子
- **算子 ID**：`DQ-010-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/consistency.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/consistency.py:12)

##### 算子内容

检查带标签样本的文本描述是否包含与标签匹配的关键词，用于衡量标签和文本是否一致。

##### 计算方式

1. 读取标签字段 `manifest.labels["field"]`；
2. 从 `profile` 中选取用于文本判断的字段；
3. 从 `manifest.expectations["label_keywords"]` 获取标签-关键词映射；
4. 逐样本检查文本中是否命中该标签对应关键词；
5. 一致样本数 / 检查样本数 = 一致率；
6. 将一致率映射为得分；
7. 输出未命中的样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.labels.field` | 标签字段 | `str \| None` |
| `manifest.expectations.label_keywords` | 标签关键词映射 | `dict[str, list[str]]` |
| `profile.rows_for_analysis` | 抽样行数据 | `list[dict[str, Any]]` |
| `profile` 中的文本字段 | 供拼接检查的文本列 | `list[str]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 检查样本数、一致样本数、一致率、文本字段 | `dict[str, Any]` |
| `score` | 内容一致性得分 | `float` |
| `sample_issues` | 不一致样本 | `list[dict[str, Any]]` |

### 4.7 DQ-011 类型一致性

#### 领域关键词与数据集类型一致性检查算子

- **算子名称**：领域关键词与数据集类型一致性检查算子
- **算子 ID**：`DQ-011-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/type_consistency.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/type_consistency.py:13)

##### 算子内容

检查样本内容和数据集类型是否与领域关键词一致，用于判断“数据集类型”和“样本内容”是否属于同一业务领域。

##### 计算方式

1. 从 `get_domain_keywords(manifest)` 取领域关键词；
2. 遍历抽样行，检查文本是否命中关键词；
3. 计算样本领域命中率；
4. 读取 `dataset_type_keywords` 判断 `manifest.dataset_type` 是否包含领域型关键词；
5. 将样本命中率和类型匹配度平均后得到得分。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.dataset_type` | 数据集类型 | `str` |
| `manifest.domain` | 数据集领域 | `str` |
| `profile.rows_for_analysis` | 抽样样本 | `list[dict[str, Any]]` |
| `domain_keywords` | 领域关键词 | `list[str]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 数据集类型、领域、领域关键词、样本领域命中率 | `dict[str, Any]` |
| `score` | 类型一致性得分 | `float` |
| `sample_issues` | 未命中领域关键词的样本 | `list[dict[str, Any]]` |

### 4.8 DQ-012 内容干净性

#### 4.8.1 完全重复样本率检查算子

- **算子名称**：完全重复样本率检查算子
- **算子 ID**：`DQ-012-OP-001`
- **代码位置**：
  - [dataeval/operators/data_quality/cleanliness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/cleanliness.py:13)

##### 算子内容

检查数据集中完全重复的样本占比。

##### 计算方式

1. 读取 `profile["duplicate_rate"]` 和 `profile["duplicate_rows"]`；
2. 使用重复率作为主原始值；
3. 重复率越低得分越高；
4. 若重复率超过推荐阈值，给出去重建议。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.duplicate_rate` | 完全重复率 | `float` |
| `profile.duplicate_rows` | 重复样本数 | `int` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 重复样本数、重复率 | `dict[str, Any]` |
| `score` | 内容干净性得分 | `float` |

#### 4.8.2 空白文本与异常短文本检查算子

- **算子名称**：空白文本与异常短文本检查算子
- **算子 ID**：`DQ-012-OP-002`
- **代码位置**：
  - [dataeval/operators/data_quality/cleanliness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/cleanliness.py:46)

##### 算子内容

检查文本字段中是否存在空白、极短、无意义或噪声文本。

##### 计算方式

1. 识别文本字段；
2. 遍历抽样行；
3. 对每个非空文本字段统计长度；
4. 若文本长度小于 `min_text_length`，记为异常短文本；
5. 异常短文本率越高，得分越低。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.rows_for_analysis` | 抽样样本 | `list[dict[str, Any]]` |
| `text_fields` | 文本字段列表 | `list[str]` |
| `manifest.expectations.min_text_length` | 最小文本长度阈值 | `int` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文本字段、检查文本数、异常短文本数、异常短文本率 | `dict[str, Any]` |
| `score` | 内容干净性得分 | `float` |
| `sample_issues` | 异常短文本样本 | `list[dict[str, Any]]` |

#### 4.8.3 近似重复文本检查算子

- **算子名称**：近似重复文本检查算子
- **算子 ID**：`DQ-012-OP-003`
- **代码位置**：
  - [dataeval/operators/data_quality/cleanliness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/cleanliness.py:91)

##### 算子内容

识别语义上或字符上高度相似的文本样本，帮助发现近似重复、模板化或批量导入数据。

##### 计算方式

1. 识别文本字段；
2. 对每条样本做分词和 Token 集合化；
3. 使用 Jaccard 相似度逐条对比历史样本；
4. 若相似度达到 `near_duplicate_threshold`，记为近似重复；
5. 统计近似重复率并映射为得分。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.rows_for_analysis` | 抽样样本 | `list[dict[str, Any]]` |
| `text_fields` | 文本字段列表 | `list[str]` |
| `manifest.expectations.near_duplicate_threshold` | 相似阈值 | `float` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文本字段、检查文本数、近似重复数、近似重复率 | `dict[str, Any]` |
| `score` | 内容干净性得分 | `float` |
| `sample_issues` | 近似重复样本 | `list[dict[str, Any]]` |

#### 4.8.4 文本信息熵检查算子

- **算子名称**：文本信息熵检查算子
- **算子 ID**：`DQ-012-OP-004`
- **代码位置**：
  - [dataeval/operators/data_quality/cleanliness.py](/Users/cici/code/dataEval/dataeval/operators/data_quality/cleanliness.py:138)

##### 算子内容

用 Token 多样性近似衡量文本信息量，判断文本是否过于模板化、重复化或低信息密度。

##### 计算方式

1. 读取 `profile["text_token_count"]` 与 `profile["unique_text_token_count"]`；
2. 计算词项多样性 = 唯一 Token 数 / Token 总数；
3. 读取目标阈值 `information_entropy_target`；
4. 按“多样性 / 目标阈值”归一化；
5. 多样性越低，得分越低；
6. 若低于问题阈值则输出警告样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.text_token_count` | 文本 Token 总数 | `int` |
| `profile.unique_text_token_count` | 唯一 Token 数 | `int` |
| `manifest.expectations.information_entropy_target` | 目标阈值 | `float` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文本 Token 总数、唯一 Token 数、词项多样性 | `dict[str, Any]` |
| `score` | 内容干净性得分 | `float` |
| `sample_issues` | 低信息量提示 | `list[dict[str, Any]]` |

---

## 5. 模型应用指标

### 5.1 MA-013 内容多样性

#### 5.1.1 类别覆盖率与分布熵检查算子

- **算子名称**：类别覆盖率与分布熵检查算子
- **算子 ID**：`MA-013-OP-001`
- **代码位置**：
  - [dataeval/operators/model_application/diversity.py](/Users/cici/code/dataEval/dataeval/operators/model_application/diversity.py:13)

##### 算子内容

检查标签类别是否覆盖预期集合，并衡量类别分布是否均衡。

##### 计算方式

1. 读取 `manifest.labels["classes"]` 作为预期类别；
2. 读取 `profile["label_counts"]` 作为观察到的类别分布；
3. 计算类别覆盖率 = 已观察类别数 / 预期类别数；
4. 计算归一化分布熵；
5. 将覆盖率与分布熵平均后得到得分；
6. 输出缺失类别。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.labels.classes` | 预期类别 | `list[str]` |
| `profile.label_counts` | 类别计数 | `dict[str, int]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 类别样本分布、类别覆盖率、归一化分布熵、缺失类别 | `dict[str, Any]` |
| `score` | 内容多样性得分 | `float` |
| `sample_issues` | 缺失类别列表 | `list[dict[str, Any]]` |

#### 5.1.2 文本词汇多样性检查算子

- **算子名称**：文本词汇多样性检查算子
- **算子 ID**：`MA-013-OP-002`
- **代码位置**：
  - [dataeval/operators/model_application/diversity.py](/Users/cici/code/dataEval/dataeval/operators/model_application/diversity.py:43)

##### 算子内容

检查文本 token 的去重程度，用于衡量语料表达的丰富性。

##### 计算方式

1. 读取 `profile["text_token_count"]` 与 `profile["unique_text_token_count"]`；
2. 计算词汇多样性 = 唯一 Token 数 / Token 总数；
3. 与目标阈值 `minimum_lexical_diversity` 比较；
4. 结果越低，得分越低；
5. 输出目标阈值和实际值。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.text_token_count` | 文本 Token 总数 | `int` |
| `profile.unique_text_token_count` | 唯一 Token 数 | `int` |
| `manifest.expectations.minimum_lexical_diversity` | 最低词汇多样性阈值 | `float` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文本 Token 总数、唯一 Token 数、词汇多样性、目标阈值 | `dict[str, Any]` |
| `score` | 内容多样性得分 | `float` |
| `sample_issues` | 低多样性提示 | `list[dict[str, Any]]` |

### 5.2 MA-014 规模完整性

#### 5.2.1 样本规模门槛检查算子

- **算子名称**：样本规模门槛检查算子
- **算子 ID**：`MA-014-OP-001`
- **代码位置**：
  - [dataeval/operators/model_application/scale_completeness.py](/Users/cici/code/dataEval/dataeval/operators/model_application/scale_completeness.py:12)

##### 算子内容

检查样本总数是否达到训练或评测所需的最低规模要求。

##### 计算方式

1. 读取 `manifest.expectations["minimum_samples"]`；
2. 读取 `profile["sample_count"]`；
3. 若配置了最低样本数，则以 `sample_count / minimum` 归一化；
4. 若未配置，默认视为满足；
5. 样本越少，得分越低。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.expectations.minimum_samples` | 最低样本数要求 | `int` |
| `profile.sample_count` | 实际样本数 | `int` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 实际样本数、最低样本数要求 | `dict[str, Any]` |
| `score` | 规模完整性得分 | `float` |
| `sample_issues` | 规模不足提示 | `list[dict[str, Any]]` |

#### 5.2.2 Token 规模门槛检查算子

- **算子名称**：Token 规模门槛检查算子
- **算子 ID**：`MA-014-OP-002`
- **代码位置**：
  - [dataeval/operators/model_application/scale_completeness.py](/Users/cici/code/dataEval/dataeval/operators/model_application/scale_completeness.py:39)

##### 算子内容

检查文本 Token 总量是否达到最低训练规模要求。

##### 计算方式

1. 读取 `profile["text_token_count"]`；
2. 读取 `manifest.expectations["minimum_tokens"]`；
3. 若配置最低 Token 数，则按比例计算得分；
4. 若未配置，则仅判断是否存在可用 Token；
5. Token 规模不足时给出补充建议。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.text_token_count` | 文本 Token 总数 | `int` |
| `manifest.expectations.minimum_tokens` | 最低 Token 数要求 | `int \| None` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文本 Token 总数、最低 Token 数要求 | `dict[str, Any]` |
| `score` | Token 规模得分 | `float` |
| `sample_issues` | Token 规模不足提示 | `list[dict[str, Any]]` |

#### 5.2.3 类别长尾分布检查算子

- **算子名称**：类别长尾分布检查算子
- **算子 ID**：`MA-014-OP-003`
- **代码位置**：
  - [dataeval/operators/model_application/scale_completeness.py](/Users/cici/code/dataEval/dataeval/operators/model_application/scale_completeness.py:73)

##### 算子内容

检查类别分布是否存在明显长尾，帮助判断少数类是否过弱。

##### 计算方式

1. 读取 `profile["label_counts"]`；
2. 计算最大类和最小类样本数；
3. 计算 `最小/最大类别样本比`；
4. 与 `minimum_class_balance_ratio` 阈值比较；
5. 比例越低，得分越低；
6. 输出低于阈值的类别。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.label_counts` | 标签计数 | `dict[str, int]` |
| `manifest.expectations.minimum_class_balance_ratio` | 类别平衡阈值 | `float` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 类别样本分布、最小/最大类别样本比 | `dict[str, Any]` |
| `score` | 规模完整性得分 | `float` |
| `sample_issues` | 长尾类别列表 | `list[dict[str, Any]]` |

### 5.3 MA-015 内容时效性

#### 5.3.1 最新数据时间窗口检查算子

- **算子名称**：最新数据时间窗口检查算子
- **算子 ID**：`MA-015-OP-001`
- **代码位置**：
  - [dataeval/operators/model_application/timeliness.py](/Users/cici/code/dataEval/dataeval/operators/model_application/timeliness.py:12)

##### 算子内容

检查最新样本距离当前时间是否超过允许的时效阈值。

##### 计算方式

1. 读取 `profile["timestamp_max"]`；
2. 读取 `manifest.expectations["max_age_days"]`；
3. 将最新时间与当前时间做差，得到距今天数；
4. 若超过最大允许天数，则得分下降；
5. 输出最新时间、最早时间、最大允许天数。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.timestamp_max` | 最新时间 | `datetime ISO 字符串 \| None` |
| `manifest.expectations.max_age_days` | 最大允许天数 | `int \| None` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 最早时间、最新时间、最大允许天数 | `dict[str, Any]` |
| `score` | 内容时效性得分 | `float` |
| `sample_issues` | 过期提示 | `list[dict[str, Any]]` |

#### 5.3.2 时间覆盖跨度检查算子

- **算子名称**：时间覆盖跨度检查算子
- **算子 ID**：`MA-015-OP-002`
- **代码位置**：
  - [dataeval/operators/model_application/timeliness.py](/Users/cici/code/dataEval/dataeval/operators/model_application/timeliness.py:49)

##### 算子内容

检查时间范围是否覆盖足够长，判断样本是否只集中在很短时间窗口。

##### 计算方式

1. 读取 `profile["timestamp_min"]` 和 `profile["timestamp_max"]`；
2. 计算时间覆盖天数；
3. 读取 `manifest.expectations["minimum_time_span_days"]`；
4. 若覆盖天数不足，则得分下降；
5. 输出时间覆盖跨度与阈值。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.timestamp_min` | 最早时间 | `datetime ISO 字符串 \| None` |
| `profile.timestamp_max` | 最新时间 | `datetime ISO 字符串 \| None` |
| `manifest.expectations.minimum_time_span_days` | 最低覆盖天数要求 | `int \| None` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 最早时间、最新时间、时间覆盖天数、最低覆盖天数要求 | `dict[str, Any]` |
| `score` | 内容时效性得分 | `float` |
| `sample_issues` | 时间跨度不足提示 | `list[dict[str, Any]]` |

### 5.4 MA-016 标注准确性

#### 关键标注要素完整性代理检查算子

- **算子名称**：关键标注要素完整性代理检查算子
- **算子 ID**：`MA-016-OP-001`
- **代码位置**：
  - [dataeval/operators/model_application/annotation_accuracy.py](/Users/cici/code/dataEval/dataeval/operators/model_application/annotation_accuracy.py:11)

##### 算子内容

在没有人工黄金标准的情况下，用关键字段完整性和标签合法性来代理衡量标注准确性。

##### 计算方式

1. 获取关键标注字段：
   - 优先使用 `manifest.expectations["annotation_key_fields"]`
   - 若未配置，则默认使用标签字段 + 必填字段；
2. 统计关键字段缺失情况；
3. 用非法标签数近似衡量标签错误量；
4. 将“关键字段完整率”和“标签合法性代理得分”平均；
5. 输出关键字段和问题样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `manifest.expectations.annotation_key_fields` | 关键标注字段 | `list[str] \| None` |
| `manifest.labels.field` | 标签字段 | `str \| None` |
| `profile.required_fields` | 必填字段 | `list[str]` |
| `profile.missing_by_field` | 字段缺失统计 | `dict[str, int]` |
| `profile.invalid_labels` | 非法标签样本 | `list[dict[str, Any]]` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 关键标注字段、关键字段完整率、非法标签数、标注准确性代理得分 | `dict[str, Any]` |
| `score` | 标注准确性代理得分 | `float` |
| `sample_issues` | 缺失字段与非法标签样本 | `list[dict[str, Any]]` |

### 5.5 MA-017 模型适配性

#### 5.5.1 训练可用性与任务适配代理检查算子

- **算子名称**：训练可用性与任务适配代理检查算子
- **算子 ID**：`MA-017-OP-001`
- **代码位置**：
  - [dataeval/operators/model_application/model_adaptation.py](/Users/cici/code/dataEval/dataeval/operators/model_application/model_adaptation.py:12)

##### 算子内容

综合判断数据集是否具备训练可用性，并是否与监督任务的基本要求相匹配。

##### 计算方式

1. 统计文件可读率；
2. 统计必填字段完整率；
3. 统计样本规模达标率；
4. 检查标签是否可用；
5. 将四项平均作为模型适配代理分数；
6. 输出各项指标的原始值和问题样本。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.files` | 文件扫描结果 | `list[dict[str, Any]]` |
| `profile.required_fields` | 必填字段 | `list[str]` |
| `profile.missing_by_field` | 字段缺失统计 | `dict[str, int]` |
| `profile.sample_count` | 样本数 | `int` |
| `profile.label_counts` | 标签分布 | `dict[str, int] \| None` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 文件可读率、必填字段完整率、样本规模达标率、标签可用性、平均文本长度 | `dict[str, Any]` |
| `score` | 模型适配性代理得分 | `float` |
| `sample_issues` | 训练可用性问题样本 | `list[dict[str, Any]]` |

#### 5.5.2 文本长度适配性检查算子

- **算子名称**：文本长度适配性检查算子
- **算子 ID**：`MA-017-OP-002`
- **代码位置**：
  - [dataeval/operators/model_application/model_adaptation.py](/Users/cici/code/dataEval/dataeval/operators/model_application/model_adaptation.py:69)

##### 算子内容

判断平均文本长度是否适合目标模型的输入长度窗口和任务需求。

##### 计算方式

1. 读取 `profile["average_text_token_count"]`；
2. 读取最小/最大适配长度：
   - `manifest.expectations["min_average_text_tokens"]`
   - `manifest.expectations["max_average_text_tokens"]`
3. 若平均长度低于下限，则按比例降分；
4. 若高于上限，则按超上限程度降分；
5. 若在区间内，则满分；
6. 输出适配区间与实际平均长度。

##### 输入

| 输入项 | 内容 | 格式 |
| --- | --- | --- |
| `profile.average_text_token_count` | 平均文本 Token 数 | `float` |
| `manifest.expectations.min_average_text_tokens` | 最小适配长度 | `int` |
| `manifest.expectations.max_average_text_tokens` | 最大适配长度 | `int` |

##### 输出

| 输出项 | 内容 | 格式 |
| --- | --- | --- |
| `raw_values` | 平均文本 Token 数、适配下限、适配上限 | `dict[str, Any]` |
| `score` | 文本长度适配性得分 | `float` |
| `sample_issues` | 长度不适配提示 | `list[dict[str, Any]]` |

---

## 6. 代码入口补充说明

如果你想快速定位整个算子注册入口，可以直接看：

- [dataeval/operators/registry.py](/Users/cici/code/dataEval/dataeval/operators/registry.py:1)

如果你想看指标与大类定义，可以看：

- [dataeval/spec/quality_spec.py](/Users/cici/code/dataEval/dataeval/spec/quality_spec.py:1)

---

## 7. 说明

1. 本文档描述的是**当前仓库中实际存在并已接入的算子**；
2. 算子实现以规则方法和代理指标为主，后续可以继续加入更高阶的语义模型、LLM 审查、黄金标准集评估等；
3. 若新增算子，请同步补充：
   - `dataeval/operators/registry.py`
   - `docs/metrics.md`
   - 前端算子详情说明
   - 本文档

