from __future__ import annotations

from app.capability import evaluate_conversion, get_target_format_entry
from app.models import BestPractice, Confirmation, ConversionPlan, RiskItem, StatusBadge
from app.runtime import check_runtime


def build_plan(
    dataset_id: str,
    source_format: str,
    target_format: str,
    user_parameters: dict[str, object],
) -> ConversionPlan:
    target = get_target_format_entry(target_format)
    evaluation = evaluate_conversion(dataset_id, source_format, target_format)
    runtime = check_runtime()

    status_badges = [
        StatusBadge(label="Source", value=source_format),
        StatusBadge(label="Target", value=target_format),
        StatusBadge(label="Media", value=",".join(target.mediaTypes)),
        StatusBadge(
            label="Runtime",
            value="ready" if runtime["datumaro_installed"] else "missing",
        ),
    ]

    command_preview = (
        f"datum export -if {source_format} "
        f"-f {target.datumaroExportName} -o outputs/{target_format}"
    )

    if not runtime["datumaro_installed"]:
        return ConversionPlan(
            sourceFormat=source_format,
            targetFormat=target_format,
            taskFamily=target.taskFamilies[0] if target.taskFamilies else "general",
            supportLevel="unsupported",
            feasibilityLabel="Unavailable",
            feasibilityReason="Datumaro runtime is not available on this server.",
            statusBadges=status_badges,
            riskItems=[],
            confirmations=[],
            recommendedOptions=dict(user_parameters),
            parameterSchema={"type": "object", "properties": {}},
            commandPreview=command_preview,
            bestPractices=[],
            previewStrategy=target.previewStrategy,
        )

    return ConversionPlan(
        sourceFormat=source_format,
        targetFormat=target_format,
        taskFamily=target.taskFamilies[0] if target.taskFamilies else "general",
        supportLevel=evaluation.supportLevel,
        feasibilityLabel=evaluation.feasibilityLabel,
        feasibilityReason=evaluation.feasibilityReason,
        statusBadges=status_badges,
        riskItems=[RiskItem.model_validate(item) for item in evaluation.riskItems],
        confirmations=[Confirmation.model_validate(item) for item in evaluation.confirmations],
        recommendedOptions=dict(user_parameters),
        parameterSchema={"type": "object", "properties": {}},
        commandPreview=command_preview,
        bestPractices=[
            BestPractice(
                title="Run preview first",
                description="Validate structure before full conversion.",
            )
        ],
        previewStrategy=target.previewStrategy,
    )
