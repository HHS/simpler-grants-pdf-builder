import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import boto3
from botocore.response import StreamingBody
from botocore.stub import Stubber

from nofos.as_word_retrieval import WordRetrievalError, retrieve_word

BUCKET = "example-as-synthetic"
KEY = "incoming/SYNTHETIC-REVIEW.docx"
VERSION = "example-version"
ETAG = '"example-etag"'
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
