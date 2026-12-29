import hashlib
import os
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import boto3
from botocore.exceptions import ConnectTimeoutError, ReadTimeoutError
from botocore.response import StreamingBody
from botocore.stub import Stubber
from django.core.management import CommandError, call_command
from django.test import override_settings
from urllib3.exceptions import ProtocolError

from nofos.as_word_retrieval import (
    TemporaryWordRetrievalError,
    WordRetrievalError,
    retrieve_word,
)

BUCKET = "example-as-synthetic"
KEY = "incoming/SYNTHETIC-REVIEW.docx"
VERSION = "example-version"
ETAG = '"0123456789abcdef0123456789abcdef-2"'
FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "design_pilot"
    / "full_fy27_review.docx"
)


class WordRetrievalTests(TestCase):
    def setUp(self):
        self.s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="inert-test-key",
            aws_secret_access_key="inert-test-secret",
        )
        self.addCleanup(self.s3.close)
        self.stub = self.enterContext(Stubber(self.s3))
        self.addCleanup(self.stub.assert_no_pending_responses)
        self.scratch = Path(self.enterContext(TemporaryDirectory()))

    def register(self, data, *, declared=None, request=None, response=None):
        declared = len(data) if declared is None else declared
        stream = BytesIO(data)
        self.stub.add_response(
            "get_object",
            {
                "Body": StreamingBody(stream, declared),
                "ContentLength": declared,
                "VersionId": VERSION,
                "ETag": ETAG,
                **(response or {}),
            },
            {"Bucket": BUCKET, "Key": KEY, **(request or {"VersionId": VERSION})},
        )
        return stream

    def fetch(self, max_bytes, **pin):
        return retrieve_word(
            self.s3,
            bucket=BUCKET,
            key=KEY,
            scratch_dir=self.scratch,
            max_bytes=max_bytes,
            **pin,
        )

    @patch("nofos.as_word_retrieval._CHUNK_SIZE", 8192)
    def test_version_pins_fixture_and_returns_a_seekable_exact_copy(self):
        data = FIXTURE.read_bytes()
        stream = self.register(data)
        with self.fetch(len(data), version_id=VERSION) as retrieved:
            self.assertTrue(stream.closed)
            self.assertEqual(retrieved.size, len(data))
            self.assertEqual(retrieved.sha256, hashlib.sha256(data).hexdigest())
            self.assertEqual(retrieved.file.read(), data)
            retrieved.file.seek(0)
            self.assertEqual(retrieved.file.read(4), b"PK\x03\x04")
        self.assertTrue(retrieved.file.closed)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def run_verification(self, source):
        stdout = StringIO()
        with patch.dict(os.environ, AS_VERIFY_SOURCE=source):
            call_command("verify_as_word_retrieval", stdout=stdout)
        return stdout.getvalue()

    @staticmethod
    def source():
        return f"arn:aws:s3:::{BUCKET}/incoming/SAMPLE"

    def head(self, version, **changes):
        key = f"incoming/SAMPLE_v{version}.docx"
        self.stub.add_response(
            "head_object",
            {
                "ETag": ETAG,
                "ContentLength": 4,
                "ServerSideEncryption": "AES256",
                **changes,
            },
            {"Bucket": BUCKET, "Key": key},
        )
        return {"Key": key, "IfMatch": changes.get("ETag", ETAG)}

    @patch.dict(os.environ, ENVIRONMENT="infra-dev")
    @patch("boto3.Session")
    def test_verification_pins_each_sample_to_its_own_metadata(self, session):
        session.return_value.get_credentials.return_value.method = "container-role"
        session.return_value.client.return_value = self.s3
        first = self.register(b"data", request=self.head(7))
        other = '"' + "a" * 32 + '"'
        second = self.register(
            b"next", request=self.head(8, ETag=other), response={"ETag": other}
        )
        self.assertEqual(
            self.run_verification(self.source()),
            "Both DEV samples passed conditional read and length checks.\n",
        )
        self.assertTrue(first.closed and second.closed)

    @patch.dict(os.environ, ENVIRONMENT="infra-dev")
    @patch("boto3.Session")
    def test_missing_second_sample_cannot_report_success_or_expose_key(self, session):
        session.return_value.get_credentials.return_value.method = "container-role"
        session.return_value.client.return_value = self.s3
        first = self.register(b"data", request=self.head(7))
        key = "incoming/SAMPLE_v8.docx"
        self.stub.add_client_error(
            "head_object",
            service_error_code="NoSuchKey",
            service_message=key,
            http_status_code=404,
            expected_params={"Bucket": BUCKET, "Key": key},
        )
        with self.assertRaisesRegex(
            CommandError, "^AS retrieval verification failed\\.$"
        ):
            self.run_verification(self.source())
        self.assertTrue(first.closed)

    @patch.dict(os.environ, ENVIRONMENT="infra-dev")
    @patch("boto3.Session")
    def test_verification_stops_on_bad_metadata_or_changed_size(self, session):
        session.return_value.get_credentials.return_value.method = "container-role"
        session.return_value.client.return_value = self.s3
        for bad in (
            {"ETag": "*"},
            {"ServerSideEncryption": "aws:kms"},
            {"ContentLength": 15 * 1024 * 1024 + 1},
        ):
            self.head(7, **bad)
            with self.assertRaisesRegex(
                CommandError, "Unexpected DEV fixture metadata"
            ):
                self.run_verification(self.source())
        self.register(b"extra", request=self.head(7))
        with self.assertRaisesRegex(CommandError, "Fixture length changed"):
            self.run_verification(self.source())

    @patch.dict(os.environ, ENVIRONMENT="infra-dev")
    @patch("boto3.Session")
    def test_verification_rejects_unsafe_configuration_before_creating_session(
        self, session
    ):
        source = self.source()
        for environment in ("prod", "dev", ""):
            with patch.dict(os.environ, ENVIRONMENT=environment), self.assertRaises(
                CommandError
            ):
                self.run_verification(source)
        with override_settings(DEBUG=True), self.assertRaises(CommandError):
            self.run_verification(source)
        for bad in (
            "",
            source + "*",
            source + "/nested",
            source.replace("incoming/", "processed/"),
        ):
            with self.subTest(bad=bad), self.assertRaises(CommandError):
                self.run_verification(bad)
        session.assert_not_called()

    @patch.dict(os.environ, ENVIRONMENT="infra-dev")
    @patch("boto3.Session")
    def test_verification_rejects_operator_credentials_and_redacts_errors(
        self, session
    ):
        session.return_value.get_credentials.return_value.method = "env"
        with self.assertRaisesRegex(CommandError, "task role"):
            self.run_verification(self.source())
        session.return_value.client.assert_not_called()

        session.return_value.get_credentials.return_value.method = "container-role"
        session.return_value.client.side_effect = OSError(f"{BUCKET}/{KEY}")
        with self.assertRaisesRegex(
            CommandError, "^AS retrieval verification failed\\.$"
        ):
            self.run_verification(self.source())

    def test_conditional_etag_and_cleanup_after_consumer_exception(self):
        stream = self.register(b"data", request={"IfMatch": ETAG})
        with self.assertRaisesRegex(RuntimeError, "consumer failed"):
            with self.fetch(4, etag=ETAG) as retrieved:
                self.assertEqual(retrieved.file.read(), b"data")
                raise RuntimeError("consumer failed")
        self.assertTrue(stream.closed)
        self.assertTrue(retrieved.file.closed)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_changed_object_does_not_fall_back_to_unconditional_get(self):
        self.stub.add_client_error(
            "get_object",
            service_error_code="PreconditionFailed",
            http_status_code=412,
            expected_params={"Bucket": BUCKET, "Key": KEY, "IfMatch": ETAG},
        )
        with self.assertRaisesRegex(WordRetrievalError, "source changed"):
            with self.fetch(10, etag=ETAG):
                self.fail("A changed object reached its consumer")
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_access_failure_message_does_not_expose_source_details(self):
        self.stub.add_client_error(
            "get_object",
            service_error_code="AccessDenied",
            service_message=f"Not allowed to read {BUCKET}/{KEY}",
            http_status_code=403,
            expected_params={"Bucket": BUCKET, "Key": KEY, "VersionId": VERSION},
        )
        with self.assertRaises(WordRetrievalError) as failure:
            with self.fetch(10, version_id=VERSION):
                self.fail("An inaccessible object reached its consumer")
        self.assertNotIn(KEY, str(failure.exception))
        self.assertTrue(failure.exception.__suppress_context__)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_interrupted_get_and_stream_are_retryable_and_redacted(self):
        with patch.object(
            self.s3, "get_object", side_effect=ConnectTimeoutError(endpoint_url=KEY)
        ) as get:
            with self.assertRaises(TemporaryWordRetrievalError) as error:
                with self.fetch(4, version_id=VERSION):
                    self.fail("Timed out before receiving the response")
            get.assert_called_once()
            self.assertNotIn(KEY, str(error.exception))
        stream = self.register(b"data")
        with patch.object(
            StreamingBody,
            "read",
            side_effect=[b"da", ReadTimeoutError(endpoint_url=KEY)],
        ):
            with self.assertRaises(TemporaryWordRetrievalError) as error:
                with self.fetch(4, version_id=VERSION):
                    self.fail("Partial source reached the consumer")
        self.assertNotIn(KEY, str(error.exception))
        self.assertTrue(error.exception.__suppress_context__)
        self.assertTrue(stream.closed)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_streaming_body_connection_reset_is_retryable(self):
        stream = self.register(b"data")
        with patch.object(stream, "read", side_effect=[b"da", ProtocolError(KEY)]):
            with self.assertRaises(TemporaryWordRetrievalError) as error:
                with self.fetch(4, version_id=VERSION):
                    self.fail("Partial source reached the consumer")
        self.assertNotIn(KEY, str(error.exception))
        self.assertTrue(stream.closed)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_service_errors_retry_only_recognized_temporary_failures(self):
        for status, code, expected in [
            (400, "RequestTimeout", TemporaryWordRetrievalError),
            (503, "SlowDown", TemporaryWordRetrievalError),
            (500, "InternalError", TemporaryWordRetrievalError),
            (404, "NoSuchKey", WordRetrievalError),
            (400, "InvalidRequest", WordRetrievalError),
        ]:
            with self.subTest(code=code):
                self.stub.add_client_error(
                    "get_object",
                    service_error_code=code,
                    http_status_code=status,
                    service_message=KEY,
                )
                with self.assertRaises(expected) as error:
                    with self.fetch(4, version_id=VERSION):
                        self.fail("Failed retrieval reached consumer")
                self.assertNotIn(KEY, str(error.exception))

    def test_rejects_invalid_pins_before_any_request(self):
        for pin in (
            {},
            {"version_id": "null"},
            {"etag": "*"},
            {"etag": '""'},
            {"version_id": VERSION, "etag": ETAG},
        ):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                with self.fetch(10, **pin):
                    self.fail("An invalid pin reached its consumer")

    def test_rejects_wrong_version_and_unacceptable_sizes_and_closes_streams(self):
        for data, declared, version in (
            (b"data", 4, "another-version"),
            (b"", 0, VERSION),
            (b"data", 5, VERSION),
            (b"", 4, VERSION),
            (b"extra", 4, VERSION),
        ):
            with self.subTest(declared=declared, actual=len(data), version=version):
                stream = self.register(
                    data, declared=declared, response={"VersionId": version}
                )
                with self.assertRaises(WordRetrievalError):
                    with self.fetch(4, version_id=VERSION):
                        self.fail("Invalid bytes reached their consumer")
                self.assertTrue(stream.closed)
                self.assertEqual(list(self.scratch.iterdir()), [])
