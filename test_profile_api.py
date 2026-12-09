
from backend.database.connection import SessionLocal
from backend.database.models import Dataset

from backend.api.routes import (
    load_dataset_from_record,
    make_json_safe
)

from backend.data_engine.profiling import profile_dataset


db = SessionLocal()

try:

    # Get the most recently uploaded dataset
    dataset = db.query(Dataset).order_by(
        Dataset.created_at.desc()
    ).first()

    if dataset is None:
        print("No dataset found.")
    else:

        print("Dataset:", dataset.filename)

        # Load dataset from stored file
        df = load_dataset_from_record(dataset)

        print("Dataset loaded:", df.shape)

        # Run profiling
        report = profile_dataset(df)

        print("Profiling completed successfully.")

        # Convert report into JSON-compatible data
        safe_report = make_json_safe(report)

        print("JSON conversion successful.")

        print("Report keys:", safe_report.keys())

finally:
    db.close()
