# kaggle_downloader.py
import os
from kaggle.api.kaggle_api_extended import KaggleApi

def download_dataset():
    api = KaggleApi()
    api.authenticate()
    api.dataset_download_files(
        "suthakaranburaj/ecg-images-dataset", 
        path=".", 
        unzip=True
    )
    # Rename folders if needed
    os.rename("Myocardial Infarction", "Myocardial_Infarction")
    os.rename("Abnormal Heartbeat", "Abnormal_heartbeat")
    os.rename("History of MI", "History_MI")
    
if __name__ == "__main__":
    download_dataset()