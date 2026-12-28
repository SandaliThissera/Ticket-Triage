"""Release criteria, used by the pipeline definition and the local tests."""
MIN_MACRO_F1 = 0.85
MIN_CLASS_RECALL = 0.75


def check(report):
    """Return the failed criteria; an empty list means the model may be registered."""
    metrics = report["multiclass_classification_metrics"]
    limits = {"macro_f1": MIN_MACRO_F1, "min_class_recall": MIN_CLASS_RECALL}
    return [f"{name} {metrics[name]['value']:.3f} < {limit}"
            for name, limit in limits.items() if metrics[name]["value"] < limit]
