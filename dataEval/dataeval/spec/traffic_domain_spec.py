from __future__ import annotations

from typing import Any


SUPPORTED_DATASET_TYPES: list[dict[str, Any]] = [
    {
        "id": "csv_traffic_table",
        "name": "交通结构化表格数据",
        "formats": ["CSV"],
        "status": "已支持",
        "scope": "速度、流量、事件、轨迹切片、OD 统计等表格型交通数据。",
        "evaluation_mode": "Manifest 登记 + CSV 扫描画像 + 已接入质量算子",
        "notes": "当前自动化评估主路径，已支持样例预览、Schema 校验、缺失/重复/类型/标签/时效性等检测。",
    },
    {
        "id": "manifest_json",
        "name": "数据集清单",
        "formats": ["Manifest JSON"],
        "status": "已支持",
        "scope": "描述数据文件、Schema、标签、期望阈值和说明文档的接入清单。",
        "evaluation_mode": "作为评估入口和治理元数据来源",
        "notes": "所有已登记数据集均通过 manifest_path 定位清单并驱动扫描。",
    },
    {
        "id": "json_geojson_traffic",
        "name": "交通记录 JSON / GeoJSON",
        "formats": ["JSON", "GeoJSON"],
        "status": "规划中",
        "scope": "路网、设施、空间事件、轨迹点序列等半结构化交通数据。",
        "evaluation_mode": "待接入 reader 后复用 Schema、空间字段和时序一致性检测。",
        "notes": "目前可登记清单，自动扫描画像暂未作为主路径开放。",
    },
    {
        "id": "parquet_arrow",
        "name": "大规模轨迹 / 传感器列式数据",
        "formats": ["Parquet", "Arrow"],
        "status": "规划中",
        "scope": "大规模 GPS 轨迹、车路协同传感器、检测器秒级记录。",
        "evaluation_mode": "待接入列式文件 reader 与分块扫描策略。",
        "notes": "适合后续面向大数据量场景扩展。",
    },
    {
        "id": "vision_dataset",
        "name": "交通视觉数据",
        "formats": ["Image", "Video", "COCO", "YOLO"],
        "status": "待接入专用画像",
        "scope": "交通监控图片、视频片段、目标检测/分割/跟踪标注数据。",
        "evaluation_mode": "平台可管理，质量评估需补充视觉样本、标注和场景覆盖画像。",
        "notes": "建议后续与交通视觉数据平台的数据接入能力协同建设。",
    },
]


TRAFFIC_DOMAIN_SPEC: dict[str, Any] = {
    "title": "交通领域数据质量评估扩展体系",
    "subtitle": "在国家高质量数据集评测规范基础上，面向交通运行、时空轨迹、安全事件和模型应用增加行业指标。",
    "positioning": "国家规范 3 大类 17 项指标仍作为底座；交通扩展指标用于增强行业解释力、演示表达和后续算子研发路线。",
    "version": "traffic-quality-extension-0.1",
    "status": "规则体系已制定，部分算子进入规则化设计阶段",
    "dimensions": [
        {
            "id": "traffic_operation",
            "name": "交通运行可信度",
            "description": "评估速度、流量、拥堵状态、路段覆盖和采样连续性是否符合交通运行规律。",
            "indicators": [
                {
                    "id": "TR-001",
                    "name": "路段与区域覆盖完整性",
                    "definition": "检查数据是否覆盖目标路段、行政区、关键走廊或交通小区，避免只覆盖局部高频区域。",
                    "operators": [
                        {
                            "id": "TR-001-OP-001",
                            "name": "目标路段覆盖率算子",
                            "method": "将数据中的 road_id/link_id 与 manifest 中声明的目标路段集合比对，计算覆盖路段数 / 目标路段数。",
                            "input": "manifest.expectations.target_road_ids、数据字段 road_id/link_id",
                            "output": "覆盖率、缺失路段清单、低覆盖风险等级",
                            "status": "规划接入",
                        },
                        {
                            "id": "TR-001-OP-002",
                            "name": "区域覆盖均衡性算子",
                            "method": "按区域或网格统计样本量，计算最大/最小覆盖差异和分布熵，识别采样过度集中问题。",
                            "input": "区域字段 district/zone_id/grid_id，或经纬度网格化结果",
                            "output": "区域样本分布、覆盖熵、低覆盖区域",
                            "status": "规划接入",
                        },
                    ],
                },
                {
                    "id": "TR-002",
                    "name": "速度与流量物理合理性",
                    "definition": "识别速度、流量、占有率等核心交通运行字段是否越界、负值或明显违背交通工程常识。",
                    "operators": [
                        {
                            "id": "TR-002-OP-001",
                            "name": "速度范围规则算子",
                            "method": "根据道路等级、城市道路/高速道路阈值，统计 speed 字段小于 0 或超过合理上限的样本比例。",
                            "input": "speed、road_class、manifest.expectations.speed_limits",
                            "output": "异常速度样本数、异常率、异常样例",
                            "status": "规则化设计",
                        },
                        {
                            "id": "TR-002-OP-002",
                            "name": "流量非负与容量约束算子",
                            "method": "检查 flow/volume 是否为非负值，并与车道数、道路等级或配置容量上限进行一致性比对。",
                            "input": "flow/volume、lane_count、road_class、capacity_limits",
                            "output": "负流量样本、容量越界样本、越界率",
                            "status": "规则化设计",
                        },
                    ],
                },
                {
                    "id": "TR-003",
                    "name": "时段连续性与峰谷覆盖",
                    "definition": "检查数据是否覆盖早晚高峰、平峰、夜间等典型交通状态，以及时间采样是否存在断档。",
                    "operators": [
                        {
                            "id": "TR-003-OP-001",
                            "name": "采样间隔连续性算子",
                            "method": "按路段或设备分组排序 timestamp，统计超过期望采样间隔的缺口数量和缺口时长。",
                            "input": "timestamp、road_id/device_id、expected_interval_minutes",
                            "output": "断档次数、最长断档、连续性得分",
                            "status": "规划接入",
                        },
                        {
                            "id": "TR-003-OP-002",
                            "name": "高峰平峰覆盖算子",
                            "method": "按时段桶统计样本，检查早高峰、晚高峰、平峰、夜间是否均有有效样本覆盖。",
                            "input": "timestamp、peak_period_config",
                            "output": "时段覆盖矩阵、缺失时段、覆盖率",
                            "status": "规划接入",
                        },
                    ],
                },
            ],
        },
        {
            "id": "traffic_spatiotemporal",
            "name": "交通时空一致性",
            "description": "评估轨迹点、OD、路网位置和时间顺序是否保持交通场景下的空间与时间一致。",
            "indicators": [
                {
                    "id": "TR-004",
                    "name": "轨迹时间顺序一致性",
                    "definition": "检查同一车辆、订单或个体轨迹的时间戳是否单调递增，是否存在异常回跳。",
                    "operators": [
                        {
                            "id": "TR-004-OP-001",
                            "name": "轨迹时间回跳检查算子",
                            "method": "按 trajectory_id/user_id 分组排序，统计相邻点 timestamp 逆序或重复异常比例。",
                            "input": "trajectory_id/user_id、timestamp",
                            "output": "时间回跳次数、异常轨迹清单、异常率",
                            "status": "规则化设计",
                        },
                    ],
                },
                {
                    "id": "TR-005",
                    "name": "空间坐标与路网匹配合理性",
                    "definition": "检查经纬度是否落在合理范围，并评估轨迹点与目标城市/路网范围的一致性。",
                    "operators": [
                        {
                            "id": "TR-005-OP-001",
                            "name": "经纬度合法性算子",
                            "method": "检查 lon/lat 是否在合法范围，并结合城市 bounding box 识别越界坐标。",
                            "input": "lon/lat、city_bbox",
                            "output": "非法坐标数、城市范围外样本数、空间越界率",
                            "status": "规则化设计",
                        },
                        {
                            "id": "TR-005-OP-002",
                            "name": "路网匹配距离代理算子",
                            "method": "在接入路网后，计算点到最近路段距离，统计超过阈值的疑似漂移点比例。",
                            "input": "lon/lat、road_network、max_match_distance",
                            "output": "漂移点比例、疑似漂移样例、匹配距离分布",
                            "status": "规划接入",
                        },
                    ],
                },
                {
                    "id": "TR-006",
                    "name": "OD 与行程逻辑一致性",
                    "definition": "检查出发地、目的地、行程距离、行程时长和平均速度之间是否互相矛盾。",
                    "operators": [
                        {
                            "id": "TR-006-OP-001",
                            "name": "行程速度反推一致性算子",
                            "method": "基于 trip_distance / trip_duration 反推平均速度，与数据字段 avg_speed 或交通常识阈值比较。",
                            "input": "origin、destination、trip_distance、trip_duration、avg_speed",
                            "output": "反推速度异常率、疑似异常行程、速度差异分布",
                            "status": "规划接入",
                        },
                    ],
                },
            ],
        },
        {
            "id": "traffic_safety_event",
            "name": "事件安全语义质量",
            "description": "评估事故、施工、拥堵、管制等交通事件字段是否完整、等级是否一致、位置时间是否可追溯。",
            "indicators": [
                {
                    "id": "TR-007",
                    "name": "事件类型与等级规范性",
                    "definition": "检查事件类型、严重程度、处置状态是否符合交通事件字典和业务编码规范。",
                    "operators": [
                        {
                            "id": "TR-007-OP-001",
                            "name": "事件类型字典匹配算子",
                            "method": "将 event_type 与 manifest.labels.classes 或交通事件字典比对，统计非法类型。",
                            "input": "event_type、event_dictionary",
                            "output": "非法事件类型、非法率、缺失类型",
                            "status": "规则化设计",
                        },
                        {
                            "id": "TR-007-OP-002",
                            "name": "严重等级一致性算子",
                            "method": "根据事件类型、持续时间、影响范围等字段检查 severity 是否与业务规则一致。",
                            "input": "event_type、severity、duration、impact_range",
                            "output": "等级疑似不一致样本、规则命中说明",
                            "status": "规划接入",
                        },
                    ],
                },
                {
                    "id": "TR-008",
                    "name": "事件时空可追溯性",
                    "definition": "检查事件是否具备发生时间、结束时间、位置、影响路段和来源渠道等追溯字段。",
                    "operators": [
                        {
                            "id": "TR-008-OP-001",
                            "name": "事件关键字段完整性算子",
                            "method": "对事件类数据集的 start_time、location/road_id、source、status 等关键字段进行必填完整率统计。",
                            "input": "事件关键字段配置、CSV 样本",
                            "output": "关键字段完整率、缺失字段排行、问题样本",
                            "status": "规则化设计",
                        },
                    ],
                },
            ],
        },
        {
            "id": "traffic_model_readiness",
            "name": "交通模型应用适配度",
            "description": "评估数据能否支撑交通预测、事件检测、轨迹分析、视觉识别等下游模型任务。",
            "indicators": [
                {
                    "id": "TR-009",
                    "name": "预测任务标签可用性",
                    "definition": "检查预测目标、预测时间窗、历史特征和标签字段是否具备训练/评测所需条件。",
                    "operators": [
                        {
                            "id": "TR-009-OP-001",
                            "name": "预测标签窗口完整性算子",
                            "method": "检查 label_field、prediction_horizon、history_window 等配置，并统计目标标签非空率。",
                            "input": "label_field、prediction_horizon、history_window、标签字段",
                            "output": "标签非空率、窗口配置完整性、任务适配等级",
                            "status": "规划接入",
                        },
                    ],
                },
                {
                    "id": "TR-010",
                    "name": "训练评测切分风险",
                    "definition": "检查时间序列和空间区域切分是否存在未来信息泄露、同轨迹跨集合泄露等问题。",
                    "operators": [
                        {
                            "id": "TR-010-OP-001",
                            "name": "时间切分泄露风险算子",
                            "method": "检查 train/validation/test 时间范围是否重叠，识别评测集早于训练集或同一轨迹跨集合泄露风险。",
                            "input": "split 字段、timestamp、trajectory_id",
                            "output": "时间重叠区间、泄露风险样本、切分建议",
                            "status": "规划接入",
                        },
                    ],
                },
            ],
        },
    ],
}
