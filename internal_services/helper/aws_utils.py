import os

import boto3
from django.conf import settings
from django.core.files.uploadedfile import InMemoryUploadedFile, TemporaryUploadedFile

from aluabot.constants import LOCAL_ENVIORNMENT_NAME

AWS_ACCESS_KEY_ID = settings.ENV("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = settings.ENV("AWS_SECRET_ACCESS_KEY")

s3_client = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
)

MAX_FILE_UPLOAD_SIZE_BYTES = int(settings.ENV("MAX_FILE_UPLOAD_SIZE_MB")) * 1024 * 1024


def upload_file_to_s3(
    bucket_name: str,
    file: InMemoryUploadedFile | TemporaryUploadedFile | str,
    file_path: str,
    file_name_to_be_uploaded: str,
) -> dict:
    try:
        if isinstance(file, (InMemoryUploadedFile, TemporaryUploadedFile)):
            file_size = file.size
        elif isinstance(file, str):
            file_size = os.path.getsize(file)
            file = open(file, "rb")
        else:
            return {"status": False, "error": "Invalid File Type in upload to s3"}

        if file_size > MAX_FILE_UPLOAD_SIZE_BYTES:
            return {
                "status": False,
                "error": f"Size of object uploaded on s3 cannot be more than {MAX_FILE_UPLOAD_SIZE_BYTES / (1024 * 1024)} MB",
            }
        if (
            settings.ENV("ENVIORNMENT") == LOCAL_ENVIORNMENT_NAME
            or settings.DEBUG == True
        ):
            local_directory = f"media/{bucket_name}/{file_path}"
            os.makedirs(local_directory, exist_ok=True)
            local_path = os.path.join(local_directory, file_name_to_be_uploaded)
            with open(local_path, "wb") as f:
                f.write(file.read())
            return {"status": True}
        else:
            s3_key = f"{file_path}{file_name_to_be_uploaded}"
            s3_client.upload_fileobj(file, bucket_name, s3_key)
            return {"status": True}
    except Exception as e:
        return {
            "status": False,
            "error": f"File Couldn't be uploaded to s3 since: {str(e)}",
        }


def get_file_from_s3(bucket_name: str, image_path: str) -> dict:
    try:
        if (
            settings.ENV("ENVIORNMENT") == LOCAL_ENVIORNMENT_NAME
            or settings.DEBUG == True
        ):
            file_path = f"media/{bucket_name}/{image_path}"
            with open(file_path, "rb") as f:
                file_data = f.read()
        else:
            response = s3_client.get_object(Bucket=bucket_name, Key=image_path)
            file_data = response["Body"].read()

        return {"status": True, "data": file_data}
    except Exception as e:
        return {"status": False, "error": str(e)}


def delete_file_from_s3(bucket_name: str, image_path: str) -> dict:
    try:
        if (
            settings.ENV("ENVIORNMENT") == LOCAL_ENVIORNMENT_NAME
            or settings.DEBUG == True
        ):
            file_path = f"media/{bucket_name}/{image_path}"
            if os.path.exists(file_path):
                os.remove(file_path)
            return {"status": True}
        else:
            s3_client.delete_object(Bucket=bucket_name, Key=image_path)
            return {"status": True}
    except Exception as e:
        return {"status": False, "error": str(e)}
