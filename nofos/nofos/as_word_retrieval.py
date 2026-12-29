"""Read one already identified Announcement Services object into scratch storage."""

import hashlib
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from tempfile import TemporaryFile
from typing import BinaryIO

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    ReadTimeoutError,
    ResponseStreamingError,
)

_CHUNK_SIZE = 64 * 1024
_INTERRUPTIONS = (
    ConnectTimeoutError,
    ReadTimeoutError,
    ConnectionClosedError,
    ResponseStreamingError,
)


class WordRetrievalError(Exception):
    """A retrieval failure whose message can be reported without source details."""


class TemporaryWordRetrievalError(ConnectionError):
    """The caller may retry this exact pin within its existing attempt budget."""


@dataclass(frozen=True)
class RetrievedWord:
    file: BinaryIO = field(repr=False)
    sha256: str = field(repr=False)
    size: int


@contextmanager
def retrieve_word(
    s3, *, bucket, key, scratch_dir, max_bytes, version_id=None, etag=None
):
    """Yield a rewound temporary file, valid only inside the caller's context.

    The trusted caller selects the authorized source, client, byte limit, and
    private task filesystem. This is transport only: it does not select the
    latest version, scan or parse Word, or authorize an import.
    """
    if not scratch_dir:
        raise ValueError("Explicit private scratch storage is required.")
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("A positive byte limit is required.")
    if (version_id is None) == (etag is None):
        raise ValueError("Supply exactly one source version or ETag.")
    if version_id is not None:
        if (
            not isinstance(version_id, str)
            or not version_id.strip()
            or version_id == "null"
        ):
            raise ValueError("A non-null S3 version is required.")
        pin = {"VersionId": version_id}
    else:
        if (
            not isinstance(etag, str)
            or len(etag) < 3
            or not (etag.startswith('"') and etag.endswith('"'))
            or any(char in etag[1:-1] for char in '"*,\r\n')
        ):
            raise ValueError("One exact source ETag is required.")
        pin = {"IfMatch": etag}

    with TemporaryFile(dir=scratch_dir) as document:
        try:
            response = s3.get_object(Bucket=bucket, Key=key, **pin)
        except ClientError as exc:
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            code = exc.response.get("Error", {}).get("Code")
            if status == 412:
                raise WordRetrievalError("The selected source changed.") from None
            if status in {408, 429, 500, 502, 503, 504} or code in {
                "RequestTimeout",
                "RequestTimeoutException",
                "SlowDown",
            }:
                raise TemporaryWordRetrievalError(
                    "Source temporarily unavailable."
                ) from None
            raise WordRetrievalError("The selected source could not be read.") from None
        except _INTERRUPTIONS:
            raise TemporaryWordRetrievalError(
                "Source connection interrupted."
            ) from None
        except BotoCoreError:
            raise WordRetrievalError("The selected source could not be read.") from None

        with closing(response["Body"]) as body:
            matches = (
                response.get("VersionId") == version_id
                if version_id is not None
                else response.get("ETag") == etag
            )
            if not matches:
                raise WordRetrievalError(
                    "The response did not match the selected source."
                )
            declared = response.get("ContentLength")
            if type(declared) is not int or not 0 < declared <= max_bytes:
                raise WordRetrievalError(
                    "The source size is outside the allowed limit."
                )

            digest = hashlib.sha256()
            size = 0
            try:
                while chunk := body.read(min(_CHUNK_SIZE, declared - size + 1)):
                    size += len(chunk)
                    if size > declared:
                        raise WordRetrievalError(
                            "The source size did not match the response."
                        )
                    digest.update(chunk)
                    document.write(chunk)
            except _INTERRUPTIONS:
                raise TemporaryWordRetrievalError(
                    "Source connection interrupted."
                ) from None
            except BotoCoreError:
                raise WordRetrievalError(
                    "The source download was interrupted."
                ) from None
            if size != declared:
                raise WordRetrievalError("The source size did not match the response.")

        document.seek(0)
        yield RetrievedWord(document, digest.hexdigest(), size)
