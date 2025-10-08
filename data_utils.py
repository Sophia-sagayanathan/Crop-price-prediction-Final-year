# data_utils.py
import pandas as pd

def preprocess_crop_csv(file_path):
    """
    Loads and preprocesses a crop CSV:
    - Combines year and month into a datetime index
    - Drops year and month columns
    """
    df = pd.read_csv(file_path)
    df['date'] = pd.to_datetime(df[['year', 'month']].assign(day=1))
    df.set_index('date', inplace=True)
    df.drop(columns=['year', 'month'], inplace=True)
    return df
