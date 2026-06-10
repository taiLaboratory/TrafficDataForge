# Manifest 与数据扫描画像

dataEval 的评估输入分为两层：

- `manifest`：数据集清单，描述数据集“声明了什么”。
- `profile`：数据扫描画像，描述程序从真实数据中“实际扫描到了什么”。

这两个对象共同进入算子，算子再输出质量评分和证据。

## Manifest 是什么

Manifest 是一个 JSON 文件，用于登记数据集的基础信息、文件列表、字段结构、标签配置、期望阈值和说明文档。

Manifest 会被 `load_manifest()` 解析为 `DatasetManifest`。

代码位置：

- `dataeval/core/manifest.py`
- `dataeval/core/models.py`

核心字段：

| 字段 | 说明 |
| --- | --- |
| `dataset_id` | 数据集唯一 ID |
| `name` | 数据集名称 |
| `dataset_type` | 数据集类型 |
| `domain` | 业务领域 |
| `files` | 数据文件列表 |
| `documentation` | 说明文档结构化内容 |
| `schema` | 字段 Schema |
| `labels` | 标签字段和标签枚举 |
| `expectations` | 评估期望和阈值 |

## Manifest 示例

```json
{
  "dataset_id": "sample-traffic",
  "name": "示例交通事件数据集",
  "dataset_type": "结构化交通事件数据集",
  "domain": "城市交通运行",
  "files": [
    {
      "path": "events.csv",
      "format": "csv",
      "encoding": "utf-8",
      "description": "交通事件样例数据"
    }
  ],
  "schema": {
    "fields": {
      "event_id": { "type": "string", "required": true },
      "event_time": { "type": "datetime", "required": true },
      "event_type": { "type": "category", "required": true },
      "description": { "type": "text", "required": false }
    }
  },
  "labels": {
    "field": "event_type",
    "classes": ["accident", "congestion", "construction"]
  },
  "expectations": {
    "minimum_samples": 1000,
    "timestamp_field": "event_time",
    "id_field": "event_id"
  }
}
```

## Profile 是什么

Profile 是程序扫描真实数据后生成的运行统计画像。它不是人工填写，也不是大模型生成。

生成入口：

```python
profile_dataset(manifest, base_dir)
```

代码位置：

- `dataeval/core/profiler.py`

当前 profiler 主路径支持 CSV 文件。对于非 CSV 文件，会在文件扫描结果中标记为不可读或暂不支持，后续可扩展对应 reader。

## Profile 常见字段

| 字段 | 说明 |
| --- | --- |
| `files` | 逐文件扫描结果 |
| `sample_count` | 样本总数 |
| `expected_fields` | Manifest 声明的字段列表 |
| `required_fields` | 必填字段列表 |
| `missing_by_field` | 各字段缺失数量 |
| `non_empty_by_field` | 各字段非空数量 |
| `unique_by_field` | 各字段唯一值数量 |
| `invalid_rows` | 必填字段缺失的问题行 |
| `type_violations` | 字段类型违规样例 |
| `duplicate_rows` | 完全重复样本数 |
| `duplicate_rate` | 完全重复率 |
| `label_field` | 标签字段名 |
| `label_counts` | 标签类别分布 |
| `invalid_labels` | 非法标签样例 |
| `timestamp_min` / `timestamp_max` | 时间范围 |
| `rows_preview` | 少量样例行 |
| `rows_for_analysis` | 算子分析用抽样行 |
| `text_token_count` | 文本 Token 总量 |
| `unique_text_token_count` | 唯一文本 Token 数 |

## Manifest 和 Profile 的关系

```text
manifest 声明：
  应该有哪些文件？
  应该有哪些字段？
  哪些字段必填？
  标签字段和合法标签是什么？
  时间字段是什么？
  样本规模期望是多少？

profile 扫描：
  实际读到了哪些文件？
  实际有多少样本？
  字段是否缺失？
  类型是否违规？
  标签分布是否异常？
  是否存在重复样本？
  时间范围是否满足期望？
```

算子会同时读取这两类信息。例如：

- 格式规范性算子会比较 manifest 中声明的 schema 和 profile 中实际读取的字段。
- 结构完整性算子会使用 manifest 中的必填字段和 profile 中的缺失统计。
- 标注规范性算子会使用 manifest 中的标签枚举和 profile 中的标签分布。
- 内容时效性算子会使用 manifest 中的时间字段配置和 profile 中的时间范围。

## API 展示

平台提供两个只读接口用于查看数据集清单和扫描画像：

```text
GET /api/datasets/{dataset_id}/manifest
GET /api/datasets/{dataset_id}/scan-profile
```

前端的数据集详情页会懒加载这两个接口，并展示摘要、表格和原始 JSON 折叠区。

## 扩展其他数据类型

如果要支持新的数据格式，一般需要扩展：

1. Manifest 中的 `files[].format` 约定。
2. `profile_dataset()` 中的 reader。
3. profile 字段统计结构。
4. 对应数据类型的专用算子。
5. 前端详情页展示字段。

建议先保持 `manifest` 和 `profile` 的核心字段稳定，再逐步增加格式专属字段。

