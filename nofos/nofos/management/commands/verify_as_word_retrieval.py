"""Check the approved DEV pair without importing it or logging its identity."""

import os
import re
from contextlib import closing
from tempfile import TemporaryDirectory

import boto3
from botocore.config import Config
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from nofos.as_word_retrieval import (
    TemporaryWordRetrievalError,
    WordRetrievalError,
    retrieve_word,
)
from nofos.readability_upload_limits import WORD_UPLOAD_BYTES


def _source():
    match = re.fullmatch(
        r"arn:aws:s3:::([a-z0-9][a-z0-9-]{1,61}[a-z0-9])/(incoming/[A-Za-z0-9][A-Za-z0-9._-]{0,124})",
        os.environ.get("AS_VERIFY_SOURCE", ""),
    )
    if not match:
        raise CommandError("Invalid or missing AS verification configuration.")
    return match.groups()


def _verify(s3, bucket, key, scratch):
    metadata = s3.head_object(Bucket=bucket, Key=key)
    size = metadata.get("ContentLength", 0)
    etag = metadata.get("ETag", "")
    if not (
        metadata.get("ServerSideEncryption") == "AES256"
        and 0 < size <= WORD_UPLOAD_BYTES
        and re.fullmatch(r'"[0-9a-fA-F]{32}(-[1-9][0-9]*)?"', etag)
    ):
        raise CommandError("Unexpected DEV fixture metadata.")
    with retrieve_word(
        s3,
        bucket=bucket,
        key=key,
        scratch_dir=scratch,
        max_bytes=WORD_UPLOAD_BYTES,
        etag=etag,
    ) as result:
        if result.size != size:
            raise CommandError("Fixture length changed.")


class Command(BaseCommand):
    help = "Verify both Announcement Services Word samples in infra-dev only."
    requires_system_checks = []

    def handle(self, *args, **options):
        if os.environ.get("ENVIRONMENT") != "infra-dev" or settings.DEBUG:
            raise CommandError("Requires infra-dev with debug disabled.")
        bucket, stem = _source()
        try:
            session = boto3.Session()
            credentials = session.get_credentials()
            if not credentials or credentials.method != "container-role":
                raise CommandError("Requires task role credentials.")
            config = Config(
                connect_timeout=5,
                read_timeout=15,
                retries={"total_max_attempts": 1},
                ignore_configured_endpoint_urls=True,
            )
            with (
                closing(
                    session.client("s3", region_name=settings.AWS_REGION, config=config)
                ) as s3,
                TemporaryDirectory(dir="/tmp") as scratch,
            ):
                for version in (7, 8):
                    _verify(s3, bucket, f"{stem}_v{version}.docx", scratch)
        except CommandError:
            raise
        except (WordRetrievalError, TemporaryWordRetrievalError) as exc:
            raise CommandError(str(exc)) from None
        except Exception:
            # SDK and filesystem exceptions can include the source or task details.
            raise CommandError("AS retrieval verification failed.") from None
        return "Both DEV samples passed conditional read and length checks."
