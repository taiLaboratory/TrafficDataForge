# 算子开发指南

dataEval 的算子按照“评估维度 -> 评估指标 -> 检测算子”的层级组织。新增算子时，应优先挂载到现有指标下；只有确实属于交通领域扩展能力时，再放入交通扩展规范。

## 当前指标体系

基础规范包含 3 大类、17 项指标：

```text
说明文档指标
  基本信息完整性
  内容特征完整性
  建设过程完整性
  应用说明完整性

数据质量指标
  格式规范性
  安全规范性
  标注规范性
  结构完整性
  内容真实性
  内容一致性
  类型一致性
  内容干净性

模型应用指标
  内容多样性
  规模完整性
  内容时效性
  标注准确性
  模型适配性
```

规范定义位置：

- `dataeval/spec/quality_spec.py`

交通领域扩展定义位置：

- `dataeval/spec/traffic_domain_spec.py`

## 算子目录

```text
dataeval/operators/
  documentation/                  # 说明文档指标算子
  data_quality/                   # 数据质量指标算子
  model_application/              # 模型应用指标算子
  base.py                         # 算子基类
  helpers.py                      # 结果构造和辅助函数
  registry.py                     # 默认注册表
```

## 算子输入

每个算子通常接收：

```python
manifest: DatasetManifest
profile: dict[str, Any]
```

`manifest` 描述数据集声明信息，`profile` 描述真实数据扫描结果。详见 `docs/manifest_profile.md`。

## 算子输出

算子输出统一为 `OperatorResult`：

| 字段 | 说明 |
| --- | --- |
| `operator_id` | 算子 ID |
| `operator_name` | 算子名称 |
| `metric_id` | 指标 ID |
| `metric_name` | 指标名称 |
| `dimension_id` | 评估维度 ID |
| `dimension_name` | 评估维度名称 |
| `status` | 运行状态 |
| `raw_values` | 原始检测值 |
| `score` | 0-100 分 |
| `risk_level` | 风险等级 |
| `evidence` | 证据说明 |
| `sample_issues` | 问题样本 |
| `confidence` | 置信度 |
| `recommendations` | 改进建议 |

模型定义位置：

- `dataeval/core/models.py`

## 新增算子的推荐步骤

1. 明确算子所属维度和指标。
2. 在对应目录中新建或修改算子文件。
3. 使用 `manifest` 和 `profile` 中已有字段计算原始值。
4. 将原始值归一化为 0-100 分。
5. 输出证据、问题样本和改进建议。
6. 在 `dataeval/operators/registry.py` 注册算子。
7. 如需阈值或关键词，优先写入 `dataeval/spec/operator_defaults.json`。
8. 增加或更新测试。
9. 更新 `docs/operator_catalog.md` 或相关文档。

## 算子 ID 命名

建议格式：

```text
<大类前缀>-<指标序号>-OP-<算子序号>
```

示例：

```text
DQ-005-OP-001
```

含义：

- `DQ`：数据质量类；
- `005`：第 5 项指标；
- `OP-001`：该指标下第 1 个算子。

## 评分建议

算子分数统一使用 0-100 分：

- 90-100：质量较好；
- 75-90：存在轻微问题；
- 60-75：需要治理；
- 60 以下：高风险。

如果检测的是比例型指标，建议先计算原始比例，再归一化。例如：

```text
完整率 = 非空单元格数 / 应检查单元格数
score = 完整率 * 100
```

如果检测的是风险型指标，建议使用扣分逻辑。例如：

```text
score = max(0, 100 - 风险命中率 * 100)
```

## 证据和问题样本

开源项目中，算子输出不应只给分数，还要说明为什么。

建议每个算子至少输出：

- `raw_values`：原始统计值；
- `evidence`：自然语言证据；
- `sample_issues`：少量问题样本；
- `recommendations`：可执行治理建议。

## 配置优先级

当前算子配置采用两层来源：

1. 仓库默认配置：`dataeval/spec/operator_defaults.json`
2. 数据集级覆盖配置：`manifest.expectations`

如果某个阈值是通用规则，写入默认配置；如果只适用于某个数据集，写入该数据集的 manifest。

## 当前局限

当前 30 个算子属于第一版自动化代理指标，主要用于低成本、可解释、可复现的质量评估。它们不能完全替代：

- 人工质检；
- 黄金标准集评估；
- 视觉数据专用质量检测；
- Embedding 语义一致性检测；
- LLM-as-Judge 文档和语义审查；
- 模型训练后的下游效果验证。

后续增强时，应在同一指标下增加高阶算子，而不是破坏现有报告层级。

