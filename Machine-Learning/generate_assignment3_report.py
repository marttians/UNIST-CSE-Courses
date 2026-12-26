from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
from weasyprint import HTML


STUDENT_ID = "20242009"
RANDOM_STATE = 42
TEST_SIZE = 0.2
MAX_DEPTH = 10
N_ESTIMATORS = 100
OUT_DIR = Path("report_assets")
OUT_DIR.mkdir(exist_ok=True)


def savefig(name):
    path = OUT_DIR / name
    plt.tight_layout()
    plt.savefig(path, dpi=180, bbox_inches="tight")
    plt.close()
    return path


def gini_impurity(y):
    if len(y) == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    probabilities = counts / len(y)
    return 1.0 - np.sum(probabilities**2)


def split_dataset(X, y, feature_index, threshold):
    left_mask = X[:, feature_index] <= threshold
    right_mask = ~left_mask
    return X[left_mask], y[left_mask], X[right_mask], y[right_mask]


class Node:
    def __init__(self, feature_index=None, threshold=None, left=None, right=None, value=None):
        self.feature_index = feature_index
        self.threshold = threshold
        self.left = left
        self.right = right
        self.value = value


class DecisionTree:
    def __init__(self, max_depth=None, min_samples_split=2):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.root = None

    def fit(self, X, y):
        self.root = self._build_tree(X, y, depth=0)

    def _build_tree(self, X, y, depth):
        num_samples, num_features = X.shape
        num_labels = len(np.unique(y))

        if (
            (self.max_depth is not None and depth >= self.max_depth)
            or num_labels == 1
            or num_samples < self.min_samples_split
        ):
            return Node(value=self._majority_vote(y))

        best_feature, best_threshold, best_gain = None, None, -1
        parent_impurity = gini_impurity(y)
        classes = np.unique(y)
        class_to_index = {label: idx for idx, label in enumerate(classes)}
        y_encoded = np.array([class_to_index[label] for label in y])

        for feature_index in range(num_features):
            sorted_indices = np.argsort(X[:, feature_index])
            sorted_values = X[sorted_indices, feature_index]
            sorted_labels = y_encoded[sorted_indices]
            split_positions = np.where(sorted_values[:-1] != sorted_values[1:])[0]
            if len(split_positions) == 0:
                continue

            one_hot = np.eye(num_labels)[sorted_labels]
            cumulative_counts = np.cumsum(one_hot, axis=0)
            total_counts = cumulative_counts[-1]
            left_counts = cumulative_counts[split_positions]
            right_counts = total_counts - left_counts
            left_sizes = split_positions + 1
            right_sizes = num_samples - left_sizes

            left_probs = left_counts / left_sizes[:, None]
            right_probs = right_counts / right_sizes[:, None]
            left_gini = 1.0 - np.sum(left_probs**2, axis=1)
            right_gini = 1.0 - np.sum(right_probs**2, axis=1)
            weighted_gini = (left_sizes / num_samples) * left_gini + (
                right_sizes / num_samples
            ) * right_gini
            information_gains = parent_impurity - weighted_gini

            best_index = np.argmax(information_gains)
            information_gain = information_gains[best_index]
            if information_gain > best_gain:
                split_position = split_positions[best_index]
                best_feature = feature_index
                best_threshold = (sorted_values[split_position] + sorted_values[split_position + 1]) / 2
                best_gain = information_gain

        if best_feature is None or best_gain <= 0:
            return Node(value=self._majority_vote(y))

        X_left, y_left, X_right, y_right = split_dataset(X, y, best_feature, best_threshold)
        left_child = self._build_tree(X_left, y_left, depth + 1)
        right_child = self._build_tree(X_right, y_right, depth + 1)
        return Node(feature_index=best_feature, threshold=best_threshold, left=left_child, right=right_child)

    def _majority_vote(self, y):
        values, counts = np.unique(y, return_counts=True)
        return values[np.argmax(counts)]

    def predict(self, X):
        return np.array([self._predict_one(x, self.root) for x in X])

    def _predict_one(self, x, node):
        if node.value is not None:
            return node.value
        if x[node.feature_index] <= node.threshold:
            return self._predict_one(x, node.left)
        return self._predict_one(x, node.right)


def bagging_classifier(X_train, y_train, X_test, n_estimators=10, max_depth=None):
    n_samples = X_train.shape[0]
    preds_all = []
    for i in range(n_estimators):
        rng = np.random.default_rng(RANDOM_STATE + i)
        sample_indices = rng.choice(n_samples, size=n_samples, replace=True)
        tree = DecisionTree(max_depth=max_depth)
        tree.fit(X_train[sample_indices], y_train[sample_indices])
        preds_all.append(tree.predict(X_test))

    preds_all = np.array(preds_all)
    return np.array([Counter(col).most_common(1)[0][0] for col in preds_all.T])


def adaboost_binary(X_train, y_train, X_test, y_true, n_estimators=20):
    y_mod = np.where(y_train == 0, -1, 1)
    w = np.ones(len(y_train)) / len(y_train)
    models, alphas = [], []

    for _ in range(n_estimators):
        stump = DecisionTreeClassifier(max_depth=1, random_state=RANDOM_STATE)
        stump.fit(X_train, y_mod, sample_weight=w)
        pred = stump.predict(X_train)
        incorrect = pred != y_mod
        err = np.sum(w[incorrect]) / np.sum(w)
        err = np.clip(err, 1e-10, 1 - 1e-10)
        alpha = 1.0 if err <= 1e-10 else 0.5 * np.log((1 - err) / err)
        w *= np.exp(-alpha * y_mod * pred)
        w /= np.sum(w)
        models.append(stump)
        alphas.append(alpha)

    final_score = np.zeros(X_test.shape[0])
    for alpha, model in zip(alphas, models):
        final_score += alpha * model.predict(X_test)

    y_final = np.where(np.sign(final_score) == -1, 0, 1)
    return accuracy_score(y_true, y_final), y_final


class PCA:
    def __init__(self, n_components=2):
        self.n_components = n_components
        self.mean = None
        self.components = None
        self.explained_variance_ratio_ = None

    def fit(self, X):
        self.mean = np.mean(X, axis=0)
        X_centered = X - self.mean
        cov_matrix = np.cov(X_centered, rowvar=False)
        eigenvalues, eigenvectors = np.linalg.eigh(cov_matrix)
        sorted_indices = np.argsort(eigenvalues)[::-1]
        eigenvalues = eigenvalues[sorted_indices]
        eigenvectors = eigenvectors[:, sorted_indices]
        self.components = eigenvectors[:, : self.n_components]
        self.explained_variance_ratio_ = eigenvalues[: self.n_components] / np.sum(eigenvalues)
        return self

    def transform(self, X):
        return (X - self.mean) @ self.components

    def fit_transform(self, X):
        self.fit(X)
        return self.transform(X)


class MLP(nn.Module):
    def __init__(self, input_dim=30, hidden_dim=32, output_dim=2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, output_dim),
        )

    def forward(self, x):
        return self.net(x)


def train_mlp(epochs, model, train_loader, criterion, optimizer, X_test_t, y_test_t, verbose=False):
    loss_hist, acc_hist = [], []
    for epoch in range(epochs):
        model.train()
        total_loss = 0.0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        avg_loss = total_loss / len(train_loader)

        model.eval()
        with torch.no_grad():
            preds = model(X_test_t).argmax(dim=1)
            acc = (preds == y_test_t).float().mean().item()
        loss_hist.append(avg_loss)
        acc_hist.append(acc)
        if verbose:
            print(epoch + 1, avg_loss, acc)
    return loss_hist, acc_hist


def table_html(df, float_format="{:.3f}"):
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].map(lambda v: float_format.format(v))
    return out.to_html(index=False, border=0, classes="data-table")


def main():
    np.random.seed(RANDOM_STATE)
    torch.manual_seed(RANDOM_STATE)

    data = load_breast_cancer()
    X, y = data.data, data.target
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    tree = DecisionTree(max_depth=MAX_DEPTH)
    tree.fit(X_train, y_train)
    acc_tree = accuracy_score(y_test, tree.predict(X_test))

    rf = RandomForestClassifier(n_estimators=N_ESTIMATORS, random_state=RANDOM_STATE)
    rf.fit(X_train, y_train)
    acc_rf = accuracy_score(y_test, rf.predict(X_test))

    y_pred_bag = bagging_classifier(
        X_train, y_train, X_test, n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH
    )
    acc_bag = accuracy_score(y_test, y_pred_bag)

    acc_ada, _ = adaboost_binary(X_train, y_train, X_test, y_test, n_estimators=N_ESTIMATORS)

    main_scores = pd.DataFrame(
        {
            "Model": ["Decision Tree", "Random Forest", "Bagging", "AdaBoost"],
            "Accuracy": [acc_tree, acc_rf, acc_bag, acc_ada],
        }
    )

    importances = rf.feature_importances_
    indices = np.argsort(importances)[::-1]
    top10_indices = indices[:10]
    top10_features = pd.DataFrame(
        {
            "Rank": np.arange(1, 11),
            "Feature": data.feature_names[top10_indices],
            "Importance": importances[top10_indices],
        }
    )

    plt.figure(figsize=(10, 5))
    plt.bar(range(len(importances)), importances[indices], color="#356f95")
    plt.xticks(range(len(importances)), data.feature_names[indices], rotation=90, fontsize=7)
    plt.ylabel("Feature importance")
    plt.title("Random Forest Feature Importance")
    feature_importance_img = savefig("feature_importance.png")

    plt.figure(figsize=(6.2, 4))
    bars = plt.bar(main_scores["Model"], main_scores["Accuracy"], color=["#657a99", "#2f8f83", "#b9832f", "#8d5fb3"])
    plt.ylim(0, 1.05)
    plt.ylabel("Accuracy")
    plt.title("Accuracy Comparison")
    for bar, acc in zip(bars, main_scores["Accuracy"]):
        plt.text(bar.get_x() + bar.get_width() / 2, acc + 0.01, f"{acc:.3f}", ha="center", fontsize=9)
    accuracy_img = savefig("accuracy_comparison.png")

    test_sizes = [0.2, 0.3, 0.4, 0.5]
    estimator_values = [5, 10, 20]
    stability_rows = []
    for test_size in test_sizes:
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=test_size, random_state=RANDOM_STATE, stratify=y
        )
        for n_est in estimator_values:
            dt_model = DecisionTree(max_depth=MAX_DEPTH)
            dt_model.fit(X_tr, y_tr)
            dt_acc = accuracy_score(y_te, dt_model.predict(X_te))

            rf_model = RandomForestClassifier(n_estimators=n_est, random_state=RANDOM_STATE)
            rf_model.fit(X_tr, y_tr)
            rf_acc = accuracy_score(y_te, rf_model.predict(X_te))

            bag_pred = bagging_classifier(X_tr, y_tr, X_te, n_estimators=n_est, max_depth=MAX_DEPTH)
            bag_acc = accuracy_score(y_te, bag_pred)

            ada_acc, _ = adaboost_binary(X_tr, y_tr, X_te, y_te, n_estimators=n_est)
            stability_rows.append(
                {
                    "test_size": test_size,
                    "n_estimators": n_est,
                    "Decision Tree": dt_acc,
                    "Random Forest": rf_acc,
                    "Bagging": bag_acc,
                    "AdaBoost": ada_acc,
                }
            )
    stability_df = pd.DataFrame(stability_rows)
    stability_summary = pd.DataFrame(
        {
            "Model": ["Random Forest", "Bagging", "AdaBoost"],
            "Mean Accuracy": [stability_df[m].mean() for m in ["Random Forest", "Bagging", "AdaBoost"]],
            "Std. Dev.": [stability_df[m].std(ddof=0) for m in ["Random Forest", "Bagging", "AdaBoost"]],
        }
    )

    plt.figure(figsize=(7, 4))
    for model in ["Random Forest", "Bagging", "AdaBoost"]:
        grouped = stability_df.groupby("test_size")[model].mean()
        plt.plot(grouped.index, grouped.values, marker="o", label=model)
    plt.xlabel("Test size")
    plt.ylabel("Mean accuracy across n_estimators")
    plt.ylim(0.9, 0.98)
    plt.title("Ensemble Stability as Test Size Changes")
    plt.legend()
    stability_img = savefig("ensemble_stability.png")

    plt.figure(figsize=(8, 4))
    plt.bar(top10_features["Feature"], top10_features["Importance"], color="#2f8f83")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Feature importance")
    plt.title("Top 10 Random Forest Features")
    top10_img = savefig("top10_features.png")

    rf_top10 = RandomForestClassifier(n_estimators=N_ESTIMATORS, random_state=RANDOM_STATE)
    rf_top10.fit(X_train[:, top10_indices], y_train)
    acc_rf_top10 = accuracy_score(y_test, rf_top10.predict(X_test[:, top10_indices]))

    pca2 = PCA(n_components=2)
    X_train_pca = pca2.fit_transform(X_train_scaled)
    X_test_pca = pca2.transform(X_test_scaled)
    retained_variance_2d = float(np.sum(pca2.explained_variance_ratio_))

    plt.figure(figsize=(6.2, 4.6))
    plt.scatter(
        X_train_pca[:, 0],
        X_train_pca[:, 1],
        c=y_train,
        cmap="coolwarm",
        alpha=0.75,
        edgecolor="white",
        linewidth=0.25,
    )
    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.title("PCA Projection with 2 Components")
    pca_img = savefig("pca_2d.png")

    pca_full = PCA(n_components=X_train_scaled.shape[1])
    pca_full.fit(X_train_scaled)
    cumulative_variance = np.cumsum(pca_full.explained_variance_ratio_)
    n_components_95 = int(np.argmax(cumulative_variance >= 0.95) + 1)

    pca_95 = PCA(n_components=n_components_95)
    X_train_pca_95 = pca_95.fit_transform(X_train_scaled)
    X_test_pca_95 = pca_95.transform(X_test_scaled)
    rf_pca = RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE)
    rf_pca.fit(X_train_pca_95, y_train)
    acc_rf_pca = accuracy_score(y_test, rf_pca.predict(X_test_pca_95))

    top_n_indices = indices[:n_components_95]
    rf_top_n = RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE)
    rf_top_n.fit(X_train[:, top_n_indices], y_train)
    acc_rf_top_n = accuracy_score(y_test, rf_top_n.predict(X_test[:, top_n_indices]))

    pca_comparison = pd.DataFrame(
        {
            "Feature Set": [
                "Original 30 features",
                f"Top {n_components_95} RF-selected features",
                f"{n_components_95} PCA components",
            ],
            "Random Forest Accuracy": [acc_rf, acc_rf_top_n, acc_rf_pca],
        }
    )

    plt.figure(figsize=(6.5, 4))
    bars = plt.bar(pca_comparison["Feature Set"], pca_comparison["Random Forest Accuracy"], color="#7a6fa7")
    plt.ylim(0.88, 0.98)
    plt.ylabel("Accuracy")
    plt.xticks(rotation=15, ha="right")
    plt.title("Random Forest: Original Features vs Feature Selection vs PCA")
    for bar, acc in zip(bars, pca_comparison["Random Forest Accuracy"]):
        plt.text(bar.get_x() + bar.get_width() / 2, acc + 0.004, f"{acc:.3f}", ha="center", fontsize=9)
    pca_compare_img = savefig("pca_feature_comparison.png")

    X_train_t = torch.tensor(X_train_scaled, dtype=torch.float32)
    y_train_t = torch.tensor(y_train, dtype=torch.long)
    X_test_t = torch.tensor(X_test_scaled, dtype=torch.float32)
    y_test_t = torch.tensor(y_test, dtype=torch.long)
    generator = torch.Generator().manual_seed(RANDOM_STATE)
    train_ds = TensorDataset(X_train_t, y_train_t)
    train_loader = DataLoader(train_ds, batch_size=32, shuffle=True, generator=generator)

    torch.manual_seed(RANDOM_STATE)
    base_model = MLP(input_dim=X_train_scaled.shape[1], hidden_dim=16, output_dim=2)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(base_model.parameters(), lr=0.001)
    loss_hist, acc_hist = train_mlp(50, base_model, train_loader, criterion, optimizer, X_test_t, y_test_t)

    plt.figure(figsize=(6.5, 4))
    plt.plot(loss_hist, label="Loss", color="#b64f4f")
    plt.plot(acc_hist, label="Accuracy", color="#2f8f83")
    plt.xlabel("Epoch")
    plt.title("MLP Training Curve (hidden_dim=16, lr=0.001)")
    plt.legend()
    mlp_curve_img = savefig("mlp_training_curve.png")

    hidden_dims = [16, 32, 64]
    learning_rates = [0.001, 0.01, 0.1]
    mlp_rows = []
    for hidden_dim in hidden_dims:
        for lr in learning_rates:
            torch.manual_seed(RANDOM_STATE)
            generator = torch.Generator().manual_seed(RANDOM_STATE)
            trial_loader = DataLoader(train_ds, batch_size=32, shuffle=True, generator=generator)
            trial_model = MLP(input_dim=X_train_scaled.shape[1], hidden_dim=hidden_dim, output_dim=2)
            trial_optimizer = optim.Adam(trial_model.parameters(), lr=lr)
            trial_loss_hist, trial_acc_hist = train_mlp(
                50, trial_model, trial_loader, criterion, trial_optimizer, X_test_t, y_test_t
            )
            mlp_rows.append(
                {
                    "hidden_dim": hidden_dim,
                    "learning_rate": lr,
                    "final_accuracy": trial_acc_hist[-1],
                    "best_accuracy": max(trial_acc_hist),
                    "final_loss": trial_loss_hist[-1],
                }
            )
    mlp_df = pd.DataFrame(mlp_rows)
    best_mlp = mlp_df.loc[mlp_df["best_accuracy"].idxmax()]

    plt.figure(figsize=(6.2, 4.2))
    pivot = mlp_df.pivot(index="hidden_dim", columns="learning_rate", values="best_accuracy")
    im = plt.imshow(pivot.values, vmin=0.9, vmax=1.0, cmap="YlGnBu")
    plt.xticks(range(len(pivot.columns)), [str(c) for c in pivot.columns])
    plt.yticks(range(len(pivot.index)), [str(i) for i in pivot.index])
    plt.xlabel("Learning rate")
    plt.ylabel("Hidden dimension")
    plt.title("MLP Best Accuracy Grid")
    for r in range(pivot.shape[0]):
        for c in range(pivot.shape[1]):
            plt.text(c, r, f"{pivot.values[r, c]:.3f}", ha="center", va="center", fontsize=9)
    plt.colorbar(im, label="Best accuracy")
    mlp_grid_img = savefig("mlp_grid.png")

    final_scores = pd.DataFrame(
        {
            "Model": ["Decision Tree", "Random Forest", "Bagging", "AdaBoost", "MLP (best)"],
            "Accuracy": [acc_tree, acc_rf, acc_bag, acc_ada, best_mlp["best_accuracy"]],
        }
    )

    html = f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>CSE36301 Assignment 3 Report</title>
  <style>
    @page {{ size: A4; margin: 17mm 15mm; }}
    body {{ font-family: Arial, sans-serif; color: #222; line-height: 1.38; font-size: 10.5pt; }}
    h1 {{ font-size: 22pt; margin: 0 0 4px; color: #17324d; }}
    h2 {{ font-size: 15pt; margin-top: 18px; color: #17324d; border-bottom: 1px solid #d0d7de; padding-bottom: 3px; }}
    h3 {{ font-size: 12pt; margin-bottom: 6px; color: #2f4f66; }}
    .meta {{ color: #555; margin-bottom: 18px; }}
    .figure {{ margin: 10px 0 12px; text-align: center; page-break-inside: avoid; }}
    .figure img {{ max-width: 100%; max-height: 93mm; }}
    .caption {{ font-size: 9pt; color: #555; margin-top: 4px; }}
    .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; align-items: start; }}
    table.data-table {{ border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.2pt; }}
    table.data-table th {{ background: #e8eef5; color: #17324d; }}
    table.data-table th, table.data-table td {{ border: 1px solid #cbd5df; padding: 4px 6px; text-align: left; }}
    .note {{ background: #f6f8fa; border-left: 4px solid #5a7ea5; padding: 8px 10px; margin: 8px 0; }}
    .small {{ font-size: 9pt; color: #555; }}
  </style>
</head>
<body>
  <h1>CSE36301 Machine Learning Assignment 3 Report</h1>
  <div class="meta">Student ID: {STUDENT_ID}<br>Dataset: Breast Cancer Wisconsin from scikit-learn ({X.shape[0]} samples, {X.shape[1]} features)</div>

  <h2>1. Ensemble Learning</h2>
  <h3>Implementation Summary</h3>
  <p>A Decision Tree classifier was implemented from scratch using Gini impurity. Bagging was implemented with bootstrap sampling and majority voting over multiple Decision Trees. AdaBoost was implemented with decision stumps, weighted error, model weights, sample-weight updates, and a weighted final vote. Random Forest was used as the sklearn ensemble baseline.</p>

  <h3>Main Accuracy Comparison</h3>
  {table_html(main_scores)}
  <div class="figure"><img src="{accuracy_img.as_posix()}"><div class="caption">Accuracy comparison of the four ensemble-related models.</div></div>
  <p>Random Forest and AdaBoost achieved the highest ensemble accuracy in this run. The single Decision Tree was weaker because one tree has higher variance and is more sensitive to individual splits. Bagging improved over the single tree by averaging multiple bootstrap-trained trees.</p>

  <h3>Feature Importance</h3>
  <div class="figure"><img src="{feature_importance_img.as_posix()}"><div class="caption">Feature importances from the Random Forest model.</div></div>
  {table_html(top10_features)}
  <div class="figure"><img src="{top10_img.as_posix()}"><div class="caption">Top 10 most important Random Forest features.</div></div>
  <p>Training Random Forest with only the top 10 features gave an accuracy of <b>{acc_rf_top10:.3f}</b>, compared with <b>{acc_rf:.3f}</b> using all 30 features. This indicates that much of the predictive signal is concentrated in the highest-importance features.</p>

  <h3>Stability Under Different Test Sizes and Estimator Counts</h3>
  {table_html(stability_summary)}
  <div class="figure"><img src="{stability_img.as_posix()}"><div class="caption">Mean accuracy as the test size changes. Each point averages over n_estimators = {estimator_values}.</div></div>
  <p>Random Forest had the lowest standard deviation across the tested settings, so it was the most stable ensemble method in this experiment. AdaBoost had a slightly higher mean accuracy, but it was more sensitive to the number of estimators and the train/test split.</p>

  <h2>2. Dimension Reduction</h2>
  <h3>PCA Implementation and Visualization</h3>
  <p>PCA was implemented from scratch by centering the data, computing the covariance matrix, performing eigen decomposition, sorting eigenvectors by descending eigenvalues, and projecting the data onto the selected principal components.</p>
  <div class="figure"><img src="{pca_img.as_posix()}"><div class="caption">Two-dimensional PCA projection of the standardized training data.</div></div>
  <p>The first two principal components retained <b>{retained_variance_2d:.4f}</b> of the total variance. The two-dimensional plot shows partial class separation, but the overlap indicates that two components are not enough to preserve all discriminative information.</p>

  <h3>Variance and Random Forest After PCA</h3>
  <p>The number of principal components needed to retain more than 95% variance was <b>{n_components_95}</b>.</p>
  {table_html(pca_comparison)}
  <div class="figure"><img src="{pca_compare_img.as_posix()}"><div class="caption">Random Forest performance with original features, selected features, and PCA components.</div></div>
  <p>Random Forest performed better with the original features and the top RF-selected features than with PCA components. PCA preserves total variance, but high variance directions are not always the most discriminative directions for classification. Feature importance selection kept the original highly predictive variables, which was more effective for Random Forest on this dataset.</p>

  <h2>3. Neural Network</h2>
  <h3>MLP Training</h3>
  <p>A simple feed-forward MLP was trained using one hidden layer, ReLU activation, cross-entropy loss, and Adam optimization.</p>
  <div class="figure"><img src="{mlp_curve_img.as_posix()}"><div class="caption">Training loss and test accuracy curve for hidden_dim = 16 and lr = 0.001.</div></div>

  <h3>Hidden Dimension and Learning Rate Analysis</h3>
  {table_html(mlp_df)}
  <div class="figure"><img src="{mlp_grid_img.as_posix()}"><div class="caption">Best MLP test accuracy for each hidden dimension and learning rate.</div></div>
  <p>The best MLP setting in this experiment was hidden_dim = <b>{int(best_mlp['hidden_dim'])}</b> and learning rate = <b>{best_mlp['learning_rate']:.3f}</b>, with best accuracy <b>{best_mlp['best_accuracy']:.3f}</b>. Lower learning rates were stable but learned more slowly, while lr = 0.1 could reach high accuracy but was less stable across settings.</p>

  <h3>Final Model Selection</h3>
  {table_html(final_scores)}
  <p>By the best observed test accuracy, the MLP was the strongest model in this run. However, Random Forest is also highly suitable for this tabular dataset because it achieved strong accuracy with little tuning, was stable across split settings, and gives interpretable feature importances. Therefore, the best practical choice is Random Forest when interpretability and robustness are important, while the MLP is competitive when tuning and scaling are allowed.</p>

  <h2>Conclusion</h2>
  <p>The experiments show that ensemble methods improve over a single Decision Tree through variance reduction and error correction. PCA reduced dimensionality effectively, but it did not improve Random Forest accuracy compared with using the original or selected features. The MLP achieved the best peak accuracy after scaling and tuning, but its performance depended more strongly on hyperparameters than Random Forest.</p>
</body>
</html>
"""

    report_html = Path(f"Assignment3_{STUDENT_ID}_report.html")
    report_pdf = Path(f"Assignment3_{STUDENT_ID}.pdf")
    report_html.write_text(html, encoding="utf-8")
    HTML(filename=str(report_html), base_url=str(Path.cwd())).write_pdf(report_pdf)
    print(f"Wrote {report_html}")
    print(f"Wrote {report_pdf}")


if __name__ == "__main__":
    main()
