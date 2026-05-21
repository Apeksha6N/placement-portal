"""
Module 7 — Backup Storage System
Copies all S3 files to backup bucket + logs to DB
Run manually or schedule with cron: 0 2 * * * python3 backup.py
"""

import boto3
import pymysql
from datetime import datetime
import aws_config as cfg

def run_backup():
    s3     = boto3.client(
        's3',
        aws_access_key_id=cfg.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=cfg.AWS_SECRET_ACCESS_KEY,
        region_name=cfg.AWS_REGION
    )
    db     = pymysql.connect(
        host=cfg.DB_HOST, port=cfg.DB_PORT,
        user=cfg.DB_USER, password=cfg.DB_PASSWORD,
        database=cfg.DB_NAME, cursorclass=pymysql.cursors.DictCursor
    )
    backed_up = 0
    errors    = []
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")

    # Backup resumes bucket
    for bucket in [cfg.S3_RESUME_BUCKET, cfg.S3_NOTES_BUCKET]:
        try:
            objects = s3.list_objects_v2(Bucket=bucket).get('Contents', [])
            for obj in objects:
                source_key  = obj['Key']
                backup_key  = f"backup/{timestamp}/{bucket}/{source_key}"
                copy_source = {'Bucket': bucket, 'Key': source_key}
                s3.copy_object(
                    CopySource=copy_source,
                    Bucket=cfg.S3_BACKUP_BUCKET,
                    Key=backup_key
                )
                backed_up += 1
                # Log to DB
                with db.cursor() as cur:
                    cur.execute(
                        "INSERT INTO backup_log (backup_key, status) VALUES (%s, %s)",
                        (backup_key, 'success')
                    )
        except Exception as e:
            errors.append(str(e))
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO backup_log (backup_key, status) VALUES (%s, %s)",
                    (f"backup/{timestamp}/{bucket}", f'error: {e}')
                )

    db.commit()
    db.close()

    print(f"[{timestamp}] Backup complete. Files backed up: {backed_up}. Errors: {len(errors)}")
    if errors:
        for e in errors:
            print(f"  ERROR: {e}")

if __name__ == '__main__':
    run_backup()
