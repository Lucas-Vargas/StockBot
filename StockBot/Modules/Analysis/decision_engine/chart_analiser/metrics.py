from dataclasses import dataclass


@dataclass(frozen=True)
class ClassificationMetrics:
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    samples: int


def classification_metrics(
    labels: list[int],
    probabilities: list[float],
    threshold: float = 0.5,
) -> ClassificationMetrics:
    if len(labels) != len(probabilities):
        raise ValueError("labels and probabilities must have the same length.")

    true_positive = false_positive = true_negative = false_negative = 0

    for label, probability in zip(labels, probabilities, strict=True):
        prediction = 1 if probability >= threshold else 0

        if label == 1 and prediction == 1:
            true_positive += 1
        elif label == 0 and prediction == 1:
            false_positive += 1
        elif label == 0 and prediction == 0:
            true_negative += 1
        else:
            false_negative += 1

    total = len(labels)

    accuracy = (
        (true_positive + true_negative) / total
        if total
        else 0.0
    )

    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive
        else 0.0
    )

    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative
        else 0.0
    )

    f1_score = (
        (2 * precision * recall) / (precision + recall)
        if precision + recall
        else 0.0
    )

    return ClassificationMetrics(
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1_score=f1_score,
        samples=total,
    )