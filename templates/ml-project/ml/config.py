"""What to predict and from which columns. Start here for a new problem."""

from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_PATH = ROOT / "data" / "customers.csv"
MODELS_DIR = ROOT / "models"

ID = "customer_id"
TARGET = "churned"  # 0 or 1

# Only list columns you'd know at the moment of predicting. Anything recorded
# afterwards leaks the answer and makes scores look better than they are.
NUMERIC = ["tenure_months", "monthly_spend", "support_tickets", "days_since_login"]
CATEGORICAL = ["plan", "country"]
FEATURES = NUMERIC + CATEGORICAL

SEED = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
# Predict 1 at or above this probability. Lower it if missing a case costs more than a false alarm.
THRESHOLD = 0.5
