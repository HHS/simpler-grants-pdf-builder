"""Check one approved DEV fixture without importing it or logging its identity."""

import json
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
    try:
        source = json.loads(os.environ.get("AS_VERIFY_SOURCE", "null"))
    except ValueError:
        source = None
    if not (
        isinstance(source, dict)
        and source.keys() == {"bucket", "key", "etag", "sha256"}
        and all(isinstance(value, str) for value in source.values())
        and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", source["bucket"])
        and re.fullmatch(
            r"incoming/[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.docx", source["key"]
        )
        and re.fullmatch(r"[0-9a-fA-F]{32}(-[1-9][0-9]*)?", source["etag"])
        and re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
    ):
        raise CommandError("Invalid or missing AS verification configuration.")
    return source


class Command(BaseCommand):
    help = "Verify a pinned Announcement Services Word fixture in infra-dev only."
    requires_system_checks = []

    def handle(self, *args, **options):
        if os.environ.get("ENVIRONMENT") != "infra-dev" or settings.DEBUG:
            raise CommandError("Requires infra-dev with debug disabled.")
        source = _source()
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
                retrieve_word(
                    s3,
                    bucket=source["bucket"],
                    key=source["key"],
                    scratch_dir=scratch,
                    max_bytes=WORD_UPLOAD_BYTES,
                    etag=f'"{source["etag"]}"',
                ) as result,
            ):
                if result.sha256 != source["sha256"]:
                    raise CommandError("Fixture digest mismatch.")
        except CommandError:
            raise
        except (WordRetrievalError, TemporaryWordRetrievalError) as exc:
            raise CommandError(str(exc)) from None
        except Exception:
            # SDK and filesystem exceptions can include the source or task details.
            raise CommandError("AS retrieval verification failed.") from None
        return "AS retrieval verified: source pin, size and SHA-256 checks passed."
