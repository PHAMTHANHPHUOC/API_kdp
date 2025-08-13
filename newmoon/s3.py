import mimetypes
import boto3

from django.conf import settings


def upload_to_space(file_path):
    '''
    Upload a file to DigitalOcean Space
    Return the full path to file
    '''
    destination_path = f"{settings.AWS_LOCATION}/{file_path}"
    
    # Connect to DigitalOcean Space
    s3 = boto3.client('s3', endpoint_url=settings.AWS_S3_ENDPOINT_URL, aws_access_key_id=settings.AWS_ACCESS_KEY_ID, aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY)
    
    # Get the Content-Type based on file extension, this allows preview if file is an image
    content_type = mimetypes.guess_type(destination_path)[0] or 'application/octet-stream'
    
    # Upload file
    with open(file_path, 'rb') as file:
        s3.upload_fileobj(file, settings.AWS_STORAGE_BUCKET_NAME, destination_path, ExtraArgs={'ACL': 'public-read', 'ContentType': content_type})
    
    s3_path = f"{settings.AWS_S3_ENDPOINT_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/{destination_path}"
    
    return s3_path


def delete_file_from_space(filename):
    '''
    Delete a file from DigitalOcean Space
    Take ONLY the filename as the argument
    '''
    object_key = f"{settings.AWS_LOCATION}/{filename}"
    
    # Connect to DigitalOcean Space
    s3 = boto3.client('s3', endpoint_url=settings.AWS_S3_ENDPOINT_URL, aws_access_key_id=settings.AWS_ACCESS_KEY_ID, aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY)
    
    # Delete object
    s3.delete_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=object_key)
    return True