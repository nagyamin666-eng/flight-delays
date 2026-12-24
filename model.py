"""Predicts which flights will be late, and checks the predictions on later months."""

import sqlite3

import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from charts import BLUE, SOFT_INK, new_chart, save
from load_data import DB_FILE

CATEGORIES = ["origin", "carrier", "weekday", "previous_flight"]
NUMBERS = ["hour", "distance", "airport_late_share", "temp", "wind_speed", "precip", "visib"]


def logistic(categories, numbers):
    return make_pipeline(
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore"), categories),
            (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numbers),
        ),
        LogisticRegression(max_iter=1000),
    )


def boosted_trees(categories, numbers):
    return make_pipeline(
        make_column_transformer(
            (OneHotEncoder(handle_unknown="ignore", sparse_output=False), categories),
            ("passthrough", numbers),  # This model handles missing numbers itself.
        ),
        HistGradientBoostingClassifier(random_state=0),
    )


MODELS = {
    "Hour only (baseline)": logistic([], ["hour"]),
    "Logistic regression": logistic(CATEGORIES, NUMBERS),
    "Boosted trees": boosted_trees(CATEGORIES, NUMBERS),
}


def fit_and_score(model, train, test):
    """Trains on one period and returns the predicted risk for another."""
    model.fit(train[CATEGORIES + NUMBERS], train["late"])
    return model.predict_proba(test[CATEGORIES + NUMBERS])[:, 1]


def late_share_of_riskiest(risk, late, share=0.1):
    """How many of the flights with the highest predicted risk were really late."""
    count = int(len(risk) * share)
    return late.iloc[risk.argsort()[-count:]].mean()


def draw_risk_groups(risk, late):
    group = pd.qcut(pd.Series(risk).rank(method="first"), 10, labels=range(1, 11))
    percent = late.reset_index(drop=True).groupby(group, observed=True).mean() * 100

    figure, axis = new_chart("The model separates risky flights from safe ones",
                             "October to December flights in ten equal groups, from lowest to highest predicted risk")
    axis.bar(percent.index.astype(int), percent, width=0.6, color=BLUE)
    axis.set_xticks(range(1, 11))
    for i in [1, 10]:
        axis.annotate(f"{percent[i]:.0f}%", (i, percent[i]), xytext=(0, 4),
                      textcoords="offset points", ha="center")
    average = late.mean() * 100
    axis.axhline(average, color=SOFT_INK, linewidth=1.5, linestyle=(0, (4, 2.7)))
    axis.annotate(f"Average {average:.0f}%", (0.5, average), xytext=(0, 5),
                  textcoords="offset points", color=SOFT_INK)
    axis.set_xlabel("Predicted risk group")
    axis.set_ylabel("Really late or cancelled", color=SOFT_INK)
    save(figure, "risk_groups.png")


def main():
    connection = sqlite3.connect(DB_FILE)
    flights = pd.read_sql("SELECT * FROM features", connection)
    connection.close()

    # Split by date, never at random: a real prediction is always about the future.
    train = flights[flights["month"] <= 7]
    validation = flights[flights["month"].between(8, 9)]
    test = flights[flights["month"] >= 10]

    print("Trained on January to July, compared on August and September:")
    scores = {}
    for name, model in MODELS.items():
        risk = fit_and_score(model, train, validation)
        scores[name] = roc_auc_score(validation["late"], risk)
        print(f"  {name}: AUC {scores[name]:.3f}")

    best = max(scores, key=scores.get)
    print(f"\n{best} did best. Retrained on January to September, tested on October to December:")
    train = flights[flights["month"] <= 9]
    for name in dict.fromkeys(["Hour only (baseline)", best]):
        risk = fit_and_score(MODELS[name], train, test)
        print(f"  {name}: AUC {roc_auc_score(test['late'], risk):.3f}, "
              f"{late_share_of_riskiest(risk, test['late']):.1%} of its riskiest tenth were late")
    print(f"  All flights: {test['late'].mean():.1%} were late")
    draw_risk_groups(risk, test["late"])


if __name__ == "__main__":
    main()
