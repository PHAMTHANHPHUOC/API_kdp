import csv
from datetime import datetime
import time

from django.core.files.storage import default_storage
from django.db import transaction

from kdp.models import KDPDownloadProductPublish
from newmoon.utils import send_noti_telegram


def run():
    try:
        cutoff_date = datetime(2023, 9, 30)
        formatted_cutoff_date = cutoff_date.strftime('%Y-%m-%d %H:%M:%S')
        
        with transaction.atomic():
            downloaded_product_records = KDPDownloadProductPublish.objects.filter(created_at__lt=formatted_cutoff_date)
            downloaded_product_records_count = downloaded_product_records.count()
            
            print(f'Starting to delete {downloaded_product_records_count} old downloaded product records from before Jan 1st, 2023')
            
            # Write to CSV
            csv_file_path = 'download_product_file_paths.csv'
            start_time_csv = time.time()  # Measure start time for CSV writing
            with open(csv_file_path, 'w', newline='') as csvfile:
                fieldnames = ['file_path']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                current_record = 1
                
                for record in downloaded_product_records:
                    if record.publish_csv:
                        file_path = record.publish_csv.name
                        print(f'Writing download product file path to csv: {current_record}. {file_path}')
                        writer.writerow({'file_path': file_path})
                        current_record += 1
                    
            end_time_csv = time.time()  # Measure end time for CSV writing
            elapsed_time_csv = end_time_csv - start_time_csv
            print(f'CSV writing time: {elapsed_time_csv} seconds')

            print(f'Start deleting')
            start_time_delete = time.time()  # Measure start time for deletion
            downloaded_product_records.delete()
            end_time_delete = time.time()  # Measure end time for deletion
            elapsed_time_delete = end_time_delete - start_time_delete
            print(f'Deletion time: {elapsed_time_delete} seconds')

            print(f'Finished deleting {downloaded_product_records_count} old downloaded product records')
            
    except Exception as e:
        print(f"Error during download product deletion: {e}")