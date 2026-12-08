
import pandas as pd


def load_dataset(file_path):

    """
    Load a CSV dataset by trying common encodings.
    """

    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin1"]

    for encoding in encodings:

        try:

            df = pd.read_csv(file_path, encoding=encoding)

            print("Successfully loaded using encoding:", encoding)

            return df

        except UnicodeDecodeError:

            print("Failed encoding:", encoding)

    raise ValueError("Unable to decode the CSV file.")


if __name__ == "__main__":

    file_path = r"D:\AI_Business_Analytics_Agent\datasets\superstore.csv"

    df = load_dataset(file_path)

    print("\nDATASET LOADED SUCCESSFULLY")

    print("\nFirst Five Records:")
    print(df.head())

    print("\nDataset Shape:")
    print(df.shape)

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)
