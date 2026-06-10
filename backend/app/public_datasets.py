from __future__ import annotations

import csv
import io
import json
import math
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).with_name("public_datasets.json")

FIELD_LABELS = {
    "businessCategory": "业务分类",
    "primaryCategory": "数据类型",
    "dataModal": "模态类型",
    "taskTypes": "任务类型",
    "trafficScenario": "交通场景",
    "formats": "标注格式",
    "commercialUse": "是否可商用",
    "recommendation": "推荐等级",
    "scaleLevel": "数据规模",
}

IMPORT_COLUMNS = [
    ("name", "数据集名称"),
    ("primaryCategory", "一级类别"),
    ("secondaryCategory", "二级类别"),
    ("dataModal", "数据模态"),
    ("originalDataType", "数据类型（如：文本、视觉、红外、雷达、交通流、气象、工程图纸等）"),
    ("taskTypes", "主要任务"),
    ("trafficScenario", "典型场景"),
    ("coverageScenario", "覆盖场景"),
    ("recommendation", "推荐等级"),
    ("classificationReason", "分类理由"),
    ("dataFeatures", "数据特点"),
    ("riskNote", "使用/风险提示"),
    ("usageRestriction", "使用限制"),
    ("isFree", "是否免费"),
    ("isDownloaded", "是否已下载"),
    ("source", "发布来源"),
    ("year", "发布年份"),
    ("scale", "数据规模"),
    ("formats", "数据格式"),
    ("accessMethod", "获取方式"),
    ("adaptableTasks", "可适配任务（如：交通流预测，事件检测/识别，时序定位，因果推理，多模态融合，图纸审核，路况感知，应急处置，路径规划，养护分析，其他）"),
    ("businessCategory", "业务分类"),
    ("businessSubcategory", "业务子类"),
    ("businessReason", "业务分类理由"),
    ("fitProject", "适配项目"),
    ("remarks", "备注"),
    ("officialLink", "官网链接"),
]

COLUMN_ALIASES = {
    "数据集名称": "name",
    "一级类别": "primaryCategory",
    "二级类别": "secondaryCategory",
    "数据模态": "dataModal",
    "主要任务": "taskTypes",
    "典型场景": "trafficScenario",
    "覆盖场景": "coverageScenario",
    "推荐等级": "recommendation",
    "分类理由": "classificationReason",
    "数据特点": "dataFeatures",
    "使用/风险提示": "riskNote",
    "使用风险提示": "riskNote",
    "使用限制": "usageRestriction",
    "是否免费": "isFree",
    "是否已下载": "isDownloaded",
    "发布来源": "source",
    "发布机构": "source",
    "发布年份": "year",
    "数据规模": "scale",
    "数据格式": "formats",
    "标注格式": "formats",
    "获取方式": "accessMethod",
    "原表可适配任务": "adaptableTasks",
    "业务分类": "businessCategory",
    "业务子类": "businessSubcategory",
    "业务分类理由": "businessReason",
    "适配项目": "fitProject",
    "备注": "remarks",
    "官网链接": "officialLink",
    "官网": "officialLink",
    "官方链接": "officialLink",
    "id": "id",
    "ID": "id",
}

SEARCH_FIELDS = [
    "name",
    "primaryCategory",
    "secondaryCategory",
    "dataModal",
    "taskTypes",
    "trafficScenario",
    "coverageScenario",
    "formats",
    "source",
    "accessMethod",
    "adaptableTasks",
    "dataFeatures",
    "fitProject",
    "remarks",
    "businessCategory",
    "businessSubcategory",
]

SPLIT_PATTERN = re.compile(r"[、,，/；;|\n]+")
TRAFFIC_SCENARIO_SPLIT_PATTERN = re.compile(r"[、,，；;|\n]+")
XML_NS = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _split_values(value: str) -> list[str]:
    return _split_by_pattern(value, SPLIT_PATTERN)


def _split_traffic_scenarios(value: str) -> list[str]:
    return _split_by_pattern(value, TRAFFIC_SCENARIO_SPLIT_PATTERN)


def _split_by_pattern(value: str, pattern: re.Pattern[str]) -> list[str]:
    text = _text(value)
    if not text:
        return []
    parts = [part.strip(" （）()[]【】") for part in pattern.split(text)]
    return [part for part in parts if part and part not in {"无", "未知", "-"}]


def _infer_commercial(risk_note: str, access_method: str) -> str:
    text = f"{risk_note} {access_method}".lower()
    non_commercial_keywords = [
        "禁止商用", "不可商用", "非商用", "非商业", "仅科研", "研究用途", "学术用途",
        "cc by-nc", "cc-by-nc", "cc by nc", "cc by-nc-nd", "cc-by-nc-nd",
        "non-commercial", "noncommercial", "nc-nd", "by-nc-nd",
    ]
    commercial_keywords = [
        "允许商用", "可商用", "商业使用", "商用友好", "cc by 4.0", "cc-by 4.0",
        "cc by 4.5", "cc-by 4.5", "cc-by-4.0", "cc-by-4.5", "apache license 2.0",
        "apache-2.0", "apache 2.0", "mit license", "mit许可证", "bsd 3", "bsd-3",
    ]
    if any(word in text for word in non_commercial_keywords):
        return "不可商用"
    if any(word in text for word in commercial_keywords):
        return "可商用"
    return "未明确"


def _infer_scale_level(scale: str) -> str:
    text = _text(scale)
    if not text or text in {"/", "-", "--", "暂无", "未说明", "不详", "未知"}:
        return "未量化"
    upper_text = text.upper()
    has_quantified_hint = any(ch.isdigit() for ch in text) or any(word in upper_text for word in ["K", "M", "GB", "TB"])
    if any(word in text for word in ["百万", "千万", "亿", "大型", "大规模"]) or "TB" in upper_text:
        return "大型"
    if any(word in text for word in ["万", "中等", "中型"]) or "GB" in upper_text:
        return "中型"
    if any(word in text for word in ["千", "百", "小型", "小规模", "少量"]):
        return "小型"
    return "小型" if has_quantified_hint else "未量化"


def _recommendation_level(value: str) -> str:
    score = _recommendation_score(value)
    if score >= 4:
        return "高"
    if score == 3:
        return "中"
    return "低"


def _recommendation_score(value: str) -> int:
    text = _text(value)
    if text.startswith("高"):
        return 5
    if text.startswith("中高"):
        return 4
    if text.startswith("中"):
        return 3
    if "谨慎" in text or "低" in text:
        return 2
    return 1


def _stars(value: str) -> str:
    score = _recommendation_score(value)
    return "★" * score + "☆" * (5 - score)


def _normalize(item: dict[str, Any]) -> dict[str, Any]:
    normalized = {key: _text(value) for key, value in item.items() if key != "links"}
    normalized["links"] = item.get("links") or []
    normalized["commercialUse"] = _infer_commercial(normalized.get("riskNote", ""), normalized.get("accessMethod", ""))
    normalized["scaleLevel"] = _infer_scale_level(normalized.get("scale", ""))
    normalized["recommendationLevel"] = _recommendation_level(normalized.get("recommendation", ""))
    normalized["recommendationScore"] = _recommendation_score(normalized.get("recommendation", ""))
    normalized["stars"] = _stars(normalized.get("recommendation", ""))
    normalized["tags"] = [
        value
        for value in [
            normalized.get("businessCategory"),
            normalized.get("businessSubcategory"),
            *_split_values(normalized.get("taskTypes", ""))[:3],
            normalized.get("trafficScenario"),
            normalized.get("coverageScenario"),
        ]
        if value
    ][:6]
    return normalized


@lru_cache(maxsize=1)
def load_public_datasets() -> list[dict[str, Any]]:
    if not DATA_FILE.exists():
        return []
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    raw_items = payload.get("items", payload if isinstance(payload, list) else [])
    return [_normalize(item) for item in raw_items]


def build_template_csv() -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([label for _, label in IMPORT_COLUMNS])
    writer.writerow([
        "示例数据集",
        "运营监测/事件告警",
        "目标检测",
        "图像、视频",
        "视觉、结构化交通流",
        "目标检测、交通事件/事故检测与预警",
        "城市道路",
        "城市道路、路侧监控、车载/自动驾驶",
        "高",
        "可按名称、数据类型、任务描述补充分类理由",
        "覆盖多天气、多时段路侧监控场景",
        "按官方许可协议使用",
        "允许商用，学术研究需引用",
        "免费",
        "否",
        "发布机构或官网",
        "2024",
        "10000 张图像",
        "COCO、JSON",
        "https://example.com/download",
        "目标检测、交通安全分析",
        "运营",
        "交通事件检测",
        "用于交通运营监测和事件识别",
        "示例项目",
        "备注信息",
        "https://example.com",
    ])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def _column_index(cell_ref: str) -> int:
    letters = re.sub(r"[^A-Z]", "", cell_ref.upper())
    value = 0
    for char in letters:
        value = value * 26 + ord(char) - ord("A") + 1
    return max(value - 1, 0)


def _shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    values: list[str] = []
    for item in root.findall("main:si", XML_NS):
        texts = [node.text or "" for node in item.findall(".//main:t", XML_NS)]
        values.append("".join(texts))
    return values


def _first_sheet_path(zf: zipfile.ZipFile) -> str:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    first_sheet = workbook.find("main:sheets/main:sheet", XML_NS)
    if first_sheet is None:
        raise ValueError("Excel 中没有可读取的工作表")
    rel_id = first_sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    for rel in rels:
        if rel.attrib.get("Id") == rel_id:
            target = rel.attrib["Target"]
            return posixpath.normpath(posixpath.join("xl", target))
    raise ValueError("无法定位 Excel 第一张工作表")


def _cell_value(cell: ET.Element, shared: list[str]) -> str:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.findall(".//main:t", XML_NS)).strip()
    value_node = cell.find("main:v", XML_NS)
    if value_node is None or value_node.text is None:
        return ""
    raw = value_node.text
    if cell_type == "s":
        index = int(float(raw))
        return shared[index] if 0 <= index < len(shared) else ""
    return raw.strip()


def _parse_xlsx(content: bytes) -> list[dict[str, str]]:
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        shared = _shared_strings(zf)
        sheet_path = _first_sheet_path(zf)
        root = ET.fromstring(zf.read(sheet_path))
    rows: list[list[str]] = []
    for row in root.findall(".//main:sheetData/main:row", XML_NS):
        values: list[str] = []
        for cell in row.findall("main:c", XML_NS):
            index = _column_index(cell.attrib.get("r", "A1"))
            while len(values) <= index:
                values.append("")
            values[index] = _cell_value(cell, shared)
        if any(value.strip() for value in values):
            rows.append(values)
    return _rows_to_records(rows)


def _parse_csv(content: bytes) -> list[dict[str, str]]:
    text = content.decode("utf-8-sig")
    return _rows_to_records(list(csv.reader(io.StringIO(text))))


def _resolve_import_field(header: str) -> str:
    header = _text(header)
    compact = header.replace(" ", "").replace("\n", "")
    if header in COLUMN_ALIASES:
        return COLUMN_ALIASES[header]
    if compact.startswith("数据类型"):
        return "originalDataType"
    if compact.startswith("数据规模"):
        return "scale"
    if compact.startswith("获取方式"):
        return "accessMethod"
    if compact.startswith("覆盖场景"):
        return "coverageScenario"
    if compact.startswith("可适配任务") or compact.startswith("原表可适配任务"):
        return "adaptableTasks"
    if compact.startswith("使用限制"):
        return "usageRestriction"
    if compact.startswith("数据特点"):
        return "dataFeatures"
    if compact.startswith("官网") or compact.startswith("官方链接"):
        return "officialLink"
    return header


def _rows_to_records(rows: list[list[str]]) -> list[dict[str, Any]]:
    if not rows:
        return []
    headers = [_text(value) for value in rows[0]]
    import_fields = {name for name, _ in IMPORT_COLUMNS}
    records: list[dict[str, Any]] = []
    for row in rows[1:]:
        raw = {headers[index]: _text(value) for index, value in enumerate(row) if index < len(headers)}
        item: dict[str, Any] = {}
        official_link = ""
        for header, value in raw.items():
            field = _resolve_import_field(header)
            if field == "officialLink":
                official_link = value
            elif field in COLUMN_ALIASES.values() or field in import_fields:
                item[field] = value
        if official_link:
            item["links"] = [{"label": "官网", "url": official_link}]
        if item.get("name"):
            records.append(item)
    return records


def import_public_dataset_file(filename: str, content: bytes) -> dict[str, Any]:
    suffix = Path(filename).suffix.lower()
    if suffix == ".xlsx":
        records = _parse_xlsx(content)
    elif suffix == ".csv":
        records = _parse_csv(content)
    else:
        raise ValueError("仅支持导入 .xlsx 或 .csv 文件")
    if not records:
        raise ValueError("未读取到有效数据集记录，请确认表头包含“数据集名称”")
    items: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        item: dict[str, Any] = {}
        for key, value in record.items():
            item[key] = value if key == "links" else _text(value)
        item["id"] = item.get("id") or f"pub_{index:04d}"
        item["index"] = str(index)
        item.setdefault("links", [])
        items.append(item)
    payload = {"sourceFile": filename, "total": len(items), "items": items}
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    load_public_datasets.cache_clear()
    return {"imported": len(items), "sourceFile": filename}


def _matches_query(item: dict[str, Any], query: str) -> bool:
    if not query:
        return True
    q = query.lower()
    return any(q in _text(item.get(field)).lower() for field in SEARCH_FIELDS)


def _matches_filter(item: dict[str, Any], field: str, expected: str | None) -> bool:
    if not expected or expected == "全部":
        return True
    value = _text(item.get(field))
    if field == "commercialUse":
        return expected == value
    if field == "recommendation":
        return expected == _recommendation_level(value)
    if field == "trafficScenario":
        return expected in _split_traffic_scenarios(value) or expected in value
    if field in {"taskTypes", "formats", "dataModal"}:
        return expected in _split_values(value) or expected in value
    return expected == value or expected in value


def filter_public_datasets(filters: dict[str, str | None]) -> list[dict[str, Any]]:
    query = _text(filters.get("q"))
    rows = [item for item in load_public_datasets() if _matches_query(item, query)]
    for field in FIELD_LABELS:
        rows = [item for item in rows if _matches_filter(item, field, filters.get(field))]
    return rows


def _distribution(
    items: list[dict[str, Any]],
    field: str,
    *,
    split: bool = False,
    denominator: int | None = None,
) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    for item in items:
        if field == "trafficScenario":
            values = _split_traffic_scenarios(_text(item.get(field)))
        else:
            values = _split_values(_text(item.get(field))) if split else [_text(item.get(field))]
        for value in values:
            if value:
                counter[value] += 1
    total = denominator or sum(counter.values()) or 1
    return [
        {"label": label, "value": count, "percentage": round(count * 100 / total, 1)}
        for label, count in counter.most_common()
    ]


def _primary_distribution(items: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    for item in items:
        if field == "trafficScenario":
            values = _split_traffic_scenarios(_text(item.get(field)))
        else:
            values = _split_values(_text(item.get(field)))
        if values:
            counter[values[0]] += 1
    total = len(items) or 1
    return [
        {"label": label, "value": count, "percentage": round(count * 100 / total, 1)}
        for label, count in counter.most_common()
    ]


def get_filter_options() -> dict[str, list[str]]:
    items = load_public_datasets()
    options: dict[str, list[str]] = {}
    split_fields = {"taskTypes", "formats", "dataModal"}
    for field in FIELD_LABELS:
        values: set[str] = set()
        for item in items:
            if field == "trafficScenario":
                values.update(_split_traffic_scenarios(_text(item.get(field))))
            elif field in split_fields:
                values.update(_split_values(_text(item.get(field))))
            else:
                value = _text(item.get(field))
                if value:
                    values.add(value)
        if field == "commercialUse":
            options[field] = ["可商用", "不可商用", "未明确"]
        elif field == "recommendation":
            options[field] = ["低", "中", "高"]
        elif field == "scaleLevel":
            options[field] = ["小型", "中型", "大型", "未量化"]
        else:
            options[field] = sorted(values)
    return options


def get_public_dataset_stats() -> dict[str, Any]:
    items = load_public_datasets()
    business = _distribution(items, "businessCategory")
    return {
        "total": len(items),
        "businessDistribution": business,
        "dataTypeDistribution": _distribution(items, "primaryCategory", split=False)[:8],
        "modalDistribution": _distribution(items, "dataModal", split=True)[:8],
        "trafficScenarioDistribution": _distribution(items, "trafficScenario", denominator=len(items)),
        "taskTypeDistribution": _distribution(items, "taskTypes", split=True, denominator=len(items)),
        "overviewTrafficScenarioDistribution": _primary_distribution(items, "trafficScenario"),
        "overviewTaskTypeDistribution": _primary_distribution(items, "taskTypes"),
        "recommendationDistribution": _distribution(items, "recommendation"),
        "filterOptions": get_filter_options(),
        "hotKeywords": ["目标检测", "交通流预测", "轨迹预测", "车道线检测", "行人检测", "VQA", "事故检测", "路面病害", "多模态"],
    }


def _year_sort_key(item: dict[str, Any]) -> tuple[int, int, str]:
    years = [int(value) for value in re.findall(r"(?:19|20)\d{2}", _text(item.get("year")))]
    if not years:
        return (1, 0, item.get("name", ""))
    return (0, -max(years), item.get("name", ""))


def search_public_datasets(filters: dict[str, str | None], page: int, page_size: int, sort: str) -> dict[str, Any]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    rows = filter_public_datasets(filters)
    if sort == "name":
        rows.sort(key=lambda item: item.get("name", ""))
    elif sort == "year":
        rows.sort(key=_year_sort_key)
    elif sort == "businessCategory":
        rows.sort(key=lambda item: (item.get("businessCategory", ""), -item.get("recommendationScore", 0)))
    else:
        rows.sort(key=lambda item: (-item.get("recommendationScore", 0), item.get("name", "")))
    total = len(rows)
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": rows[start:end],
        "total": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": max(1, math.ceil(total / page_size)),
    }


def get_public_dataset(dataset_id: str) -> dict[str, Any] | None:
    for item in load_public_datasets():
        if item.get("id") == dataset_id:
            return item
    return None
