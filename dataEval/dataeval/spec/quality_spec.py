from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IndicatorSpec:
    id: str
    code: str
    name: str
    dimension_id: str
    definition: str


@dataclass(frozen=True)
class DimensionSpec:
    id: str
    name: str
    description: str
    indicator_ids: list[str]


INDICATORS: dict[str, IndicatorSpec] = {
    "DOC-001": IndicatorSpec("DOC-001", "1", "基本信息完整性", "documentation", "应包含数据集规模、格式规范、文件结构、访问渠道及技术支持方式。"),
    "DOC-002": IndicatorSpec("DOC-002", "2", "内容特征完整性", "documentation", "应包含模态类型、数据分布情况、标签类别统计、样本示例及局限性说明等。"),
    "DOC-003": IndicatorSpec("DOC-003", "3", "建设过程完整性", "documentation", "应包含数据来源、采集方法、加工处理流程、标注规范及版本控制等。"),
    "DOC-004": IndicatorSpec("DOC-004", "4", "应用说明完整性", "documentation", "应包含使用许可、目标应用场景、评估方法、基准测试结果及典型应用案例等。"),
    "DQ-005": IndicatorSpec("DQ-005", "5", "格式规范性", "data_quality", "数据格式应符合预定标准，可直接用于人工智能模型开发和训练。"),
    "DQ-006": IndicatorSpec("DQ-006", "6", "安全规范性", "data_quality", "不包含违法违规、歧视性、商业违规或侵犯他人权益等非法内容。"),
    "DQ-007": IndicatorSpec("DQ-007", "7", "标注规范性", "data_quality", "数据标注应符合预定标注规范，并遵循设定的规范化流程。"),
    "DQ-008": IndicatorSpec("DQ-008", "8", "结构完整性", "data_quality", "数据填充完整，不包含缺失值或缺失值处于合理范围内。"),
    "DQ-009": IndicatorSpec("DQ-009", "9", "内容真实性", "data_quality", "数据真实可追溯；生成数据需符合目标场景分布规律。"),
    "DQ-010": IndicatorSpec("DQ-010", "10", "内容一致性", "data_quality", "相关联数据在语义和表达上保持匹配。"),
    "DQ-011": IndicatorSpec("DQ-011", "11", "类型一致性", "data_quality", "符合所属数据集类型的知识内涵要求。"),
    "DQ-012": IndicatorSpec("DQ-012", "12", "内容干净性", "data_quality", "数据经过严格清洗处理，不包含脏数据。"),
    "MA-013": IndicatorSpec("MA-013", "13", "内容多样性", "model_application", "数据分布的全面程度应满足目标应用场景开发和训练需求。"),
    "MA-014": IndicatorSpec("MA-014", "14", "规模完整性", "model_application", "数据集规模需达到目标应用场景训练所需的门槛。"),
    "MA-015": IndicatorSpec("MA-015", "15", "内容时效性", "model_application", "数据采集时间和更新状态应满足目标应用场景对信息实时性的要求。"),
    "MA-016": IndicatorSpec("MA-016", "16", "标注准确性", "model_application", "标注信息需精准标记模型开发和训练所需的全部关键要素。"),
    "MA-017": IndicatorSpec("MA-017", "17", "模型适配性", "model_application", "数据集应能有效提升目标应用场景中人工智能模型的性能表现。"),
}


DIMENSIONS: dict[str, DimensionSpec] = {
    "documentation": DimensionSpec(
        "documentation",
        "说明文档指标",
        "评估数据集说明文档是否完整描述数据、建设过程和使用方式。",
        ["DOC-001", "DOC-002", "DOC-003", "DOC-004"],
    ),
    "data_quality": DimensionSpec(
        "data_quality",
        "数据质量指标",
        "评估数据本体在格式、安全、结构、真实性、一致性和干净性方面的质量。",
        ["DQ-005", "DQ-006", "DQ-007", "DQ-008", "DQ-009", "DQ-010", "DQ-011", "DQ-012"],
    ),
    "model_application": DimensionSpec(
        "model_application",
        "模型应用指标",
        "评估数据集对目标模型训练、评测和应用场景的支撑程度。",
        ["MA-013", "MA-014", "MA-015", "MA-016", "MA-017"],
    ),
}


DIMENSION_ORDER = ["documentation", "data_quality", "model_application"]


def get_indicator(indicator_id: str) -> IndicatorSpec:
    return INDICATORS[indicator_id]
