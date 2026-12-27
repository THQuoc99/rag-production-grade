"""Private, path-style S3 storage. Only the optional Documents extra imports boto3."""

import re
from contextlib import closing, contextmanager
from os import environ
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.errors import ProviderError
from app.ingest.objects import MAX_BYTES


@contextmanager
def storage_errors():
    """Never pass an SDK message, URL, object key or bucket into a job or HTTP response."""
    try:
        yield
    except ClientError as exc:
        code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", 500)
        raise ProviderError("storage_unavailable", code >= 500 or code in (408, 429)) from None
    except (BotoCoreError, OSError):
        raise ProviderError("storage_unavailable") from None


class S3Store:
    def __init__(
        self,
        endpoint,
        access,
        secret,
        *,
        profile,
        region="us-east-1",
        originals="rag-documents",
        quarantine="rag-quarantine",
    ):
        parsed = urlsplit(endpoint)
        if (
            not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path.strip("/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Invalid storage endpoint")
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        ):
            raise ValueError("HTTPS required outside loopback")
        if quarantine == originals or not all(
            re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", x)
            for x in (profile, region, originals, quarantine)
        ):
            raise ValueError("Invalid storage settings")
        if not access or not secret:
            raise ValueError("Explicit credentials required")
        self.originals, self.quarantine = originals, quarantine
        self.profile, self.region = profile, region
        self.client = boto3.session.Session().client(
            "s3",
            endpoint_url=endpoint.rstrip("/"),
            region_name=region,
            aws_access_key_id=access,
            aws_secret_access_key=secret,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=3,
                read_timeout=15,
                proxies={},
                retries={"total_max_attempts": 1},
            ),
        )

    def _target(self, bucket, key):
        if (
            bucket not in {self.originals, self.quarantine}
            or not key.startswith(self.profile + "/")
            or any(part in {".", ".."} for part in key.split("/"))
        ):
            raise ProviderError("invalid_storage_key", False)
        return {"Bucket": bucket, "Key": key}

    def put(self, bucket, key, data):
        with storage_errors():
            self.client.put_object(
                **self._target(bucket, key),
                Body=data,
                IfNoneMatch="*",
                ContentType="text/plain",
                ChecksumAlgorithm="SHA256",
            )

    def stream(self, bucket, key):
        with storage_errors():
            response = self.client.get_object(**self._target(bucket, key))
            with closing(response["Body"]) as body:
                if response["ContentLength"] > MAX_BYTES:
                    raise ProviderError("size_mismatch", False)
                yield from body.iter_chunks(chunk_size=65536)

    def size(self, bucket, key):
        with storage_errors():
            return self.client.head_object(**self._target(bucket, key))["ContentLength"]

    def keys(self, bucket, prefix):
        self._target(bucket, prefix)
        with storage_errors():
            pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix)
            for page in pages:
                for obj in page.get("Contents", []):
                    yield obj["Key"]

    def delete(self, bucket, key):
        with storage_errors():
            self.client.delete_object(**self._target(bucket, key))

    def check(self):
        with storage_errors():
            for name in (self.originals, self.quarantine):
                self.client.head_bucket(Bucket=name)

    def create_buckets(self):
        """Explicit bootstrap for a fresh, private fixture only."""
        options = (
            {}
            if self.region == "us-east-1"
            else {"CreateBucketConfiguration": {"LocationConstraint": self.region}}
        )
        with storage_errors():
            for name in (self.originals, self.quarantine):
                self.client.create_bucket(Bucket=name, **options)


def configured_store():
    return S3Store(
        environ["DOCUMENTS_S3_ENDPOINT"],
        environ["DOCUMENTS_S3_ACCESS_KEY"],
        environ["DOCUMENTS_S3_SECRET_KEY"],
        profile=environ["DOCUMENTS_STORAGE_PROFILE"],
        region=environ.get("DOCUMENTS_S3_REGION", "us-east-1"),
        originals=environ.get("DOCUMENTS_ORIGINALS", "rag-documents"),
        quarantine=environ.get("DOCUMENTS_QUARANTINE", "rag-quarantine"),
    )
