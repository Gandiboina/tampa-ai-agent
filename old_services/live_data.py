import pandas as pd


def get_live_tampa_issues():
    file_path = "data/tampa_issues.csv"
    df = pd.read_csv(file_path)
    return df