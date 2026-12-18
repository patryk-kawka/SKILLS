import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    log_loss,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import (
    GroupKFold,
    KFold,
    StratifiedGroupKFold,
    StratifiedKFold,
    TimeSeriesSplit,
)


def _get_splitter(
    strategy="stratified",
    n_splits=5,
    shuffle=True,
    random_state=2020,
):
    """Zwraca obiekt dzielący indeksy na foldy w zależności od struktury danych."""
    rs = random_state if shuffle else None
    if strategy == "kfold":
        return KFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)
    if strategy == "stratified":
        return StratifiedKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)
    if strategy == "group":
        return GroupKFold(n_splits=n_splits)
    if strategy == "stratified_group":
        return StratifiedGroupKFold(n_splits=n_splits, shuffle=shuffle, random_state=rs)
    if strategy == "time":
        return TimeSeriesSplit(n_splits=n_splits)
    raise ValueError(f"Nieznana strategia podziału: {strategy}")


def _split_iter(splitter, strategy, df, target, groups=None):
    """Tworzy iterator (train_pos, test_pos) po pozycjach wierszy w df."""
    if strategy == "stratified":
        return splitter.split(df.index.values, df[target])
    if strategy == "group":
        if groups is None:
            raise ValueError("Dla strategy='group' podaj parametr groups.")
        return splitter.split(df.index.values, df[target], groups=groups)
    if strategy == "stratified_group":
        if groups is None:
            raise ValueError("Dla strategy='stratified_group' podaj parametr groups.")
        return splitter.split(df.index.values, df[target], groups=groups)
    return splitter.split(df.index.values)


def _get_predictions(estimator, X_slice, task="binary", pred_mode="proba"):
    """Zwraca prognozy modelu zgodnie z typem zadania i oczekiwanym wyjściem."""
    if task == "regression" or pred_mode in ("predict", "label"):
        return estimator.predict(X_slice)

    proba = estimator.predict_proba(X_slice)
    if task == "binary":
        return proba[:, 1]
    if task == "multiclass":
        return proba
    raise ValueError(f"Nieznany typ zadania: {task}")


def _score_predictions(y_true, y_pred, task="binary", metric="roc_auc"):
    """Liczy wybraną metrykę dla zadania regresji lub klasyfikacji."""
    if metric == "roc_auc":
        if task == "binary":
            return roc_auc_score(y_true, y_pred)
        return roc_auc_score(y_true, y_pred, multi_class="ovr", average="macro")
    if metric == "pr_auc":
        if task != "binary":
            raise ValueError("Metryka 'pr_auc' obsługuje obecnie wyłącznie task='binary'.")
        return average_precision_score(y_true, y_pred)
    if metric == "f1_macro":
        return f1_score(y_true, y_pred, average="macro")
    if metric == "f1_weighted":
        return f1_score(y_true, y_pred, average="weighted")
    if metric == "accuracy":
        return accuracy_score(y_true, y_pred)
    if metric == "log_loss":
        return log_loss(y_true, y_pred)
    if metric == "rmse":
        return root_mean_squared_error(y_true, y_pred)
    if metric == "mae":
        return mean_absolute_error(y_true, y_pred)
    if metric == "r2":
        return r2_score(y_true, y_pred)
    raise ValueError(f"Nieobsługiwana metryka: {metric}")


def cv_test_template(
    df,
    features,
    target,
    estimator_builder,
    task="binary",  # "binary" | "multiclass" | "regression"
    strategy="stratified",  # "stratified" | "kfold" | "group" | "stratified_group" | "time"
    metric="roc_auc",  # np. "roc_auc", "pr_auc", "f1_macro", "f1_weighted", "log_loss", "rmse", "mae", "r2"
    pred_mode="proba",  # "proba" | "label" | "predict"
    n_splits=5,
    shuffle=True,
    random_state=2020,
    groups=None,
    debug=False,
    *args,
    **kwargs,
):
    """
    Uniwersalny szablon pętli walidacji krzyżowej.

    estimator_builder: funkcja przyjmująca (*args, **kwargs) i zwracająca świeży
                       estymator lub Pipeline w każdym foldzie, np.:
                       lambda *a, **kw: make_pipeline(StandardScaler(), LogisticRegression(*a, **kw))
    """
    splitter = _get_splitter(
        strategy=strategy,
        n_splits=n_splits,
        shuffle=shuffle,
        random_state=random_state,
    )
    split_iter = _split_iter(splitter, strategy, df, target, groups=groups)

    train_results = []
    test_results = []
    predictions = []
    indices = []

    for train, test in split_iter:
        model = estimator_builder(*args, **kwargs)
        if debug:
            print(model)

        model.fit(df.iloc[train][features], df.iloc[train][target])

        preds_train = _get_predictions(
            model, df.iloc[train][features], task=task, pred_mode=pred_mode
        )
        preds_test = _get_predictions(
            model, df.iloc[test][features], task=task, pred_mode=pred_mode
        )

        predictions.append(
            preds_test.tolist() if hasattr(preds_test, "tolist") else list(preds_test)
        )
        indices.append(df.iloc[test].index.tolist())

        train_score = _score_predictions(
            df[target].iloc[train], preds_train, task=task, metric=metric
        )
        test_score = _score_predictions(
            df[target].iloc[test], preds_test, task=task, metric=metric
        )

        train_results.append(train_score)
        test_results.append(test_score)

        if debug:
            print(
                f"Train {metric}: {train_score:.4f} | Valid {metric}: {test_score:.4f}"
            )

    return train_results, test_results, predictions, indices


def summarize_cv_results(train_results, test_results, label="Model"):
    """Wypisuje średnią, lukę train-valid oraz rozrzut wyników między foldami."""
    train_mean = float(np.mean(train_results))
    test_mean = float(np.mean(test_results))
    test_std = float(np.std(test_results))
    test_min = float(np.min(test_results))
    test_max = float(np.max(test_results))

    print(
        f"{label} | Train mean: {train_mean:.4f} | "
        f"Valid mean: {test_mean:.4f} (gap: {train_mean - test_mean:+.4f}) | "
        f"std: {test_std:.4f} | range: <{test_min:.4f}, {test_max:.4f}>"
    )
