from __future__ import annotations

from dataeval.operators.base import QualityOperator
from dataeval.operators.data_quality import (
    AnnotationComplianceOperator,
    AnnotationGuidelineCompletenessOperator,
    AuthenticityTraceabilityOperator,
    CleanlinessOperator,
    ConstantFieldRatioOperator,
    ContentConsistencyOperator,
    FieldCompletenessOperator,
    FormatComplianceOperator,
    NearDuplicateTextOperator,
    SafetyComplianceOperator,
    SchemaTypeComplianceOperator,
    SensitiveAttributeExposureOperator,
    StructuralCompletenessOperator,
    TextInformationEntropyOperator,
    TextNoiseOperator,
    TypeConsistencyOperator,
)
from dataeval.operators.documentation import (
    ApplicationInstructionCompletenessOperator,
    BasicInformationCompletenessOperator,
    ConstructionProcessCompletenessOperator,
    ContentFeatureCompletenessOperator,
)
from dataeval.operators.model_application import (
    AnnotationAccuracyProxyOperator,
    DiversityOperator,
    LexicalDiversityOperator,
    LongTailDistributionOperator,
    ModelAdaptationProxyOperator,
    ScaleCompletenessOperator,
    TemporalCoverageOperator,
    TextLengthSuitabilityOperator,
    TimelinessOperator,
    TokenScaleCompletenessOperator,
)


def default_operators() -> list[QualityOperator]:
    return [
        BasicInformationCompletenessOperator(),
        ContentFeatureCompletenessOperator(),
        ConstructionProcessCompletenessOperator(),
        ApplicationInstructionCompletenessOperator(),
        FormatComplianceOperator(),
        SchemaTypeComplianceOperator(),
        SafetyComplianceOperator(),
        SensitiveAttributeExposureOperator(),
        AnnotationComplianceOperator(),
        AnnotationGuidelineCompletenessOperator(),
        StructuralCompletenessOperator(),
        FieldCompletenessOperator(),
        ConstantFieldRatioOperator(),
        AuthenticityTraceabilityOperator(),
        ContentConsistencyOperator(),
        TypeConsistencyOperator(),
        CleanlinessOperator(),
        TextNoiseOperator(),
        NearDuplicateTextOperator(),
        TextInformationEntropyOperator(),
        DiversityOperator(),
        LexicalDiversityOperator(),
        ScaleCompletenessOperator(),
        TokenScaleCompletenessOperator(),
        LongTailDistributionOperator(),
        TimelinessOperator(),
        TemporalCoverageOperator(),
        AnnotationAccuracyProxyOperator(),
        ModelAdaptationProxyOperator(),
        TextLengthSuitabilityOperator(),
    ]


def selected_operators(operator_ids: list[str] | None = None) -> list[QualityOperator]:
    operators = default_operators()
    if not operator_ids:
        return operators
    selected_ids = set(operator_ids)
    return [operator for operator in operators if operator.operator_id in selected_ids]
