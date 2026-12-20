from __future__ import annotations

import base64
import hashlib
import http.client
from http import HTTPStatus
import io
import json
import os
import re
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

CPPHTTPLIB_VERSION = "0.42.0"
CPPHTTPLIB_VERSION_NUM = "0x002a00"

# Configuration defaults (matching cpp-httplib)
CPPHTTPLIB_KEEPALIVE_TIMEOUT_SECOND = 5
CPPHTTPLIB_KEEPALIVE_TIMEOUT_CHECK_INTERVAL_USECOND = 10000
CPPHTTPLIB_KEEPALIVE_MAX_COUNT = 100
CPPHTTPLIB_CONNECTION_TIMEOUT_SECOND = 300
CPPHTTPLIB_CONNECTION_TIMEOUT_USECOND = 0
CPPHTTPLIB_SERVER_READ_TIMEOUT_SECOND = 5
CPPHTTPLIB_SERVER_READ_TIMEOUT_USECOND = 0
CPPHTTPLIB_SERVER_WRITE_TIMEOUT_SECOND = 5
CPPHTTPLIB_SERVER_WRITE_TIMEOUT_USECOND = 0
CPPHTTPLIB_CLIENT_READ_TIMEOUT_SECOND = 300
CPPHTTPLIB_CLIENT_READ_TIMEOUT_USECOND = 0
CPPHTTPLIB_CLIENT_WRITE_TIMEOUT_SECOND = 5
CPPHTTPLIB_CLIENT_WRITE_TIMEOUT_USECOND = 0
CPPHTTPLIB_CLIENT_MAX_TIMEOUT_MSECOND = 0
CPPHTTPLIB_EXPECT_100_THRESHOLD = 1024
CPPHTTPLIB_EXPECT_100_TIMEOUT_MSECOND = 1000
CPPHTTPLIB_PAYLOAD_MAX_LENGTH = 100 * 1024 * 1024
CPPHTTPLIB_FORM_URL_ENCODED_PAYLOAD_MAX_LENGTH = 8192
CPPHTTPLIB_RANGE_MAX_COUNT = 1024
CPPHTTPLIB_RECV_BUFSIZ = 16384
CPPHTTPLIB_SEND_BUFSIZ = 16384
CPPHTTPLIB_COMPRESSION_BUFSIZ = 16384
CPPHTTPLIB_THREAD_POOL_COUNT = max(8, (os.cpu_count() or 1) - 1)
CPPHTTPLIB_THREAD_POOL_MAX_COUNT = CPPHTTPLIB_THREAD_POOL_COUNT * 4
CPPHTTPLIB_THREAD_POOL_IDLE_TIMEOUT = 3
CPPHTTPLIB_LISTEN_BACKLOG = 5
CPPHTTPLIB_MAX_LINE_LENGTH = 32768
CPPHTTPLIB_WEBSOCKET_MAX_PAYLOAD_LENGTH = 16777216
CPPHTTPLIB_WEBSOCKET_READ_TIMEOUT_SECOND = 300
CPPHTTPLIB_WEBSOCKET_CLOSE_TIMEOUT_SECOND = 5
CPPHTTPLIB_WEBSOCKET_PING_INTERVAL_SECOND = 30
CPPHTTPLIB_WEBSOCKET_MAX_MISSED_PONGS = 0


# =====================================================================
#  ENUMS & TYPES
# =====================================================================


class SSLVerifierResponse(Enum):
    NoDecisionMade = 0
    CertificateAccepted = 1
    CertificateRejected = 2


class StatusCode(IntEnum):
    Continue_100 = 100
    SwitchingProtocol_101 = 101
    Processing_102 = 102
    EarlyHints_103 = 103
    OK_200 = 200
    Created_201 = 201
    Accepted_202 = 202
    NonAuthoritativeInformation_203 = 203
    NoContent_204 = 204
    ResetContent_205 = 205
    PartialContent_206 = 206
    MultiStatus_207 = 207
    AlreadyReported_208 = 208
    IMUsed_226 = 226
    MultipleChoices_300 = 300
    MovedPermanently_301 = 301
    Found_302 = 302
    SeeOther_303 = 303
    NotModified_304 = 304
    UseProxy_305 = 305
    unused_306 = 306
    TemporaryRedirect_307 = 307
    PermanentRedirect_308 = 308
    BadRequest_400 = 400
    Unauthorized_401 = 401
    PaymentRequired_402 = 402
    Forbidden_403 = 403
    NotFound_404 = 404
    MethodNotAllowed_405 = 405
    NotAcceptable_406 = 406
    ProxyAuthenticationRequired_407 = 407
    RequestTimeout_408 = 408
    Conflict_409 = 409
    Gone_410 = 410
    LengthRequired_411 = 411
    PreconditionFailed_412 = 412
    PayloadTooLarge_413 = 413
    UriTooLong_414 = 414
    UnsupportedMediaType_415 = 415
    RangeNotSatisfiable_416 = 416
    ExpectationFailed_417 = 417
    ImATeapot_418 = 418
    MisdirectedRequest_421 = 421
    UnprocessableContent_422 = 422
    Locked_423 = 423
    FailedDependency_424 = 424
    TooEarly_425 = 425
    UpgradeRequired_426 = 426
    PreconditionRequired_428 = 428
    TooManyRequests_429 = 429
    RequestHeaderFieldsTooLarge_431 = 431
    UnavailableForLegalReasons_451 = 451
    InternalServerError_500 = 500
    NotImplemented_501 = 501
    BadGateway_502 = 502
    ServiceUnavailable_503 = 503
    GatewayTimeout_504 = 504
    HttpVersionNotSupported_505 = 505
    VariantAlsoNegotiates_506 = 506
    InsufficientStorage_507 = 507
    LoopDetected_508 = 508
    NotExtended_510 = 510
    NetworkAuthenticationRequired_511 = 511


class Error(IntEnum):
    Success = 0
    Unknown = 1
    Connection = 2
    BindIPAddress = 3
    Read = 4
    Write = 5
    ExceedRedirectCount = 6
    Canceled = 7
    SSLConnection = 8
    SSLLoadingCerts = 9
    SSLServerVerification = 10
    SSLServerHostnameVerification = 11
    UnsupportedMultipartBoundaryChars = 12
    Compression = 13
    ConnectionTimeout = 14
    ProxyConnection = 15
    ConnectionClosed = 16
    Timeout = 17
    ResourceExhaustion = 18
    TooManyFormDataFiles = 19
    ExceedMaxPayloadSize = 20
    ExceedUriMaxLength = 21
    ExceedMaxSocketDescriptorCount = 22
    InvalidRequestLine = 23
    InvalidHTTPMethod = 24
    InvalidHTTPVersion = 25
    InvalidHeaders = 26
    MultipartParsing = 27
    OpenFile = 28
    Listen = 29
    GetSockName = 30
    UnsupportedAddressFamily = 31
    HTTPParsing = 32
    InvalidRangeHeader = 33
    SSLPeerCouldBeClosed_ = 34


def error_to_string(err: Error) -> str:
    mapping = {
        Error.Success: "Success (no error)",
        Error.Unknown: "Unknown",
        Error.Connection: "Could not establish connection",
        Error.BindIPAddress: "Failed to bind IP address",
        Error.Read: "Failed to read connection",
        Error.Write: "Failed to write connection",
        Error.ExceedRedirectCount: "Maximum redirect count exceeded",
        Error.Canceled: "Connection handling canceled",
        Error.SSLConnection: "SSL connection failed",
        Error.SSLLoadingCerts: "SSL certificate loading failed",
        Error.SSLServerVerification: "SSL server verification failed",
        Error.SSLServerHostnameVerification: "SSL server hostname verification failed",
        Error.UnsupportedMultipartBoundaryChars: "Unsupported HTTP multipart boundary characters",
        Error.Compression: "Compression failed",
        Error.ConnectionTimeout: "Connection timed out",
        Error.ProxyConnection: "Proxy connection failed",
        Error.ConnectionClosed: "Connection closed by server",
        Error.Timeout: "Read timeout",
        Error.ResourceExhaustion: "Resource exhaustion",
        Error.TooManyFormDataFiles: "Too many form data files",
        Error.ExceedMaxPayloadSize: "Exceeded maximum payload size",
        Error.ExceedUriMaxLength: "Exceeded maximum URI length",
        Error.ExceedMaxSocketDescriptorCount: "Exceeded maximum socket descriptor count",
        Error.InvalidRequestLine: "Invalid request line",
        Error.InvalidHTTPMethod: "Invalid HTTP method",
        Error.InvalidHTTPVersion: "Invalid HTTP version",
        Error.InvalidHeaders: "Invalid headers",
        Error.MultipartParsing: "Multipart parsing failed",
        Error.OpenFile: "Failed to open file",
        Error.Listen: "Failed to listen on socket",
        Error.GetSockName: "Failed to get socket name",
        Error.UnsupportedAddressFamily: "Unsupported address family",
        Error.HTTPParsing: "HTTP parsing failed",
        Error.InvalidRangeHeader: "Invalid Range header",
    }
    return mapping.get(err, "Invalid")


def status_message(status: int) -> str:
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return "Internal Server Error"


class CaseInsensitiveDict(dict):
    def __init__(self, items: Optional[Iterable[Tuple[str, str]]] = None):
        super().__init__()
        self._store: List[Tuple[str, str]] = []
        if items:
            for k, v in items:
                self.emplace(k, v)

    def emplace(self, key: str, value: str) -> None:
        self._store.append((key, value))
        super().__setitem__(key.lower(), value)

    def find(self, key: str) -> Optional[Tuple[str, str]]:
        lk = key.lower()
        for k, v in self._store:
            if k.lower() == lk:
                return (k, v)
        return None

    def equal_range(self, key: str) -> List[Tuple[str, str]]:
        lk = key.lower()
        return [(k, v) for k, v in self._store if k.lower() == lk]

    def erase(self, key: str) -> None:
        lk = key.lower()
        self._store = [(k, v) for k, v in self._store if k.lower() != lk]
        super().pop(lk, None)

    def items(self):
        return list(self._store)


Headers = CaseInsensitiveDict
Params = List[Tuple[str, str]]
Range = Tuple[int, int]
Ranges = List[Range]


# =====================================================================
#  DATA STRUCTURES
# =====================================================================


@dataclass
class UrlComponents:
    scheme: str = ""
    host: str = ""
    port: str = ""
    path: str = ""
    query: str = ""


def parse_url(url: str) -> Tuple[bool, UrlComponents]:
    uc = UrlComponents()
    parsed = urllib.parse.urlsplit(url)
    uc.scheme = parsed.scheme
    uc.host = parsed.hostname or ""
    uc.port = str(parsed.port) if parsed.port is not None else ""
    uc.path = parsed.path
    uc.query = f"?{parsed.query}" if parsed.query else ""
    return True, uc


class UserData:
    def __init__(self) -> None:
        self._entries: Dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self._entries[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._entries.get(key, default)

    def has(self, key: str) -> bool:
        return key in self._entries

    def erase(self, key: str) -> None:
        self._entries.pop(key, None)

    def clear(self) -> None:
        self._entries.clear()


@dataclass
class FormData:
    name: str = ""
    content: str = ""
    filename: str = ""
    content_type: str = ""
    headers: Headers = field(default_factory=Headers)


@dataclass
class FormField:
    name: str = ""
    content: str = ""
    headers: Headers = field(default_factory=Headers)


@dataclass
class MultipartFormData:
    fields: Dict[str, List[FormField]] = field(default_factory=dict)
    files: Dict[str, List[FormData]] = field(default_factory=dict)

    def get_field(self, key: str, idx: int = 0) -> str:
        vals = self.fields.get(key, [])
        return vals[idx].content if idx < len(vals) else ""

    def get_fields(self, key: str) -> List[str]:
        return [f.content for f in self.fields.get(key, [])]

    def has_field(self, key: str) -> bool:
        return key in self.fields

    def get_field_count(self, key: str) -> int:
        return len(self.fields.get(key, []))

    def get_file(self, key: str, idx: int = 0) -> Optional[FormData]:
        vals = self.files.get(key, [])
        return vals[idx] if idx < len(vals) else None

    def get_files(self, key: str) -> List[FormData]:
        return list(self.files.get(key, []))

    def has_file(self, key: str) -> bool:
        return key in self.files

    def get_file_count(self, key: str) -> int:
        return len(self.files.get(key, []))


@dataclass
class Request:
    method: str = ""
    path: str = ""
    matched_route: str = ""
    params: Params = field(default_factory=list)
    headers: Headers = field(default_factory=Headers)
    trailers: Headers = field(default_factory=Headers)
    body: str = ""
    remote_addr: str = ""
    remote_port: int = -1
    local_addr: str = ""
    local_port: int = -1
    version: str = "HTTP/1.1"
    target: str = ""
    form: MultipartFormData = field(default_factory=MultipartFormData)
    ranges: Ranges = field(default_factory=list)
    matches: Optional[re.Match] = None
    path_params: Dict[str, str] = field(default_factory=dict)
    is_connection_closed: Callable[[], bool] = lambda: True

    def has_header(self, key: str) -> bool:
        return self.headers.find(key) is not None

    def get_header_value(self, key: str, default: str = "", idx: int = 0) -> str:
        rng = self.headers.equal_range(key)
        return rng[idx][1] if idx < len(rng) else default

    def get_header_value_u64(self, key: str, default: int = 0, idx: int = 0) -> int:
        val = self.get_header_value(key, "", idx)
        return int(val) if val.isdigit() else default

    def get_header_value_count(self, key: str) -> int:
        return len(self.headers.equal_range(key))

    def set_header(self, key: str, val: str) -> None:
        self.headers.emplace(key, val)

    def has_param(self, key: str) -> bool:
        return any(k == key for k, _ in self.params)

    def get_param_value(self, key: str, idx: int = 0) -> str:
        vals = [v for k, v in self.params if k == key]
        return vals[idx] if idx < len(vals) else ""

    def get_param_values(self, key: str) -> List[str]:
        return [v for k, v in self.params if k == key]

    def get_param_value_count(self, key: str) -> int:
        return sum(1 for k, _ in self.params if k == key)

    def is_multipart_form_data(self) -> bool:
        ct = self.get_header_value("Content-Type")
        return ct.split(";")[0].strip().lower() == "multipart/form-data"


@dataclass
class Response:
    version: str = "HTTP/1.1"
    status: int = -1
    reason: str = ""
    headers: Headers = field(default_factory=Headers)
    trailers: Headers = field(default_factory=Headers)
    body: str = ""
    location: str = ""
    user_data: UserData = field(default_factory=UserData)
    content_length_: int = 0
    content_provider_: Optional[Callable] = None
    is_chunked_content_provider_: bool = False
    file_content_path_: str = ""
    file_content_content_type_: str = ""

    def has_header(self, key: str) -> bool:
        return self.headers.find(key) is not None

    def get_header_value(self, key: str, default: str = "", idx: int = 0) -> str:
        rng = self.headers.equal_range(key)
        return rng[idx][1] if idx < len(rng) else default

    def set_header(self, key: str, val: str) -> None:
        self.headers.emplace(key, val)

    def set_redirect(self, url: str, stat: int = StatusCode.Found_302) -> None:
        self.set_header("Location", url)
        self.status = stat if 300 <= stat < 400 else StatusCode.Found_302

    def set_content(self, s: str, content_type: str) -> None:
        self.body = s
        self.headers.erase("Content-Type")
        self.set_header("Content-Type", content_type)

    def set_content_provider(
        self,
        length_or_type: Any,
        content_type_or_provider: Any,
        provider: Optional[Callable] = None,
    ) -> None:
        if isinstance(length_or_type, int):
            self.set_header("Content-Type", content_type_or_provider)
            self.content_length_ = length_or_type
            self.content_provider_ = provider
            self.is_chunked_content_provider_ = False
        else:
            self.set_header("Content-Type", length_or_type)
            self.content_length_ = 0
            self.content_provider_ = content_type_or_provider
            self.is_chunked_content_provider_ = False

    def set_chunked_content_provider(
        self, content_type: str, provider: Callable
    ) -> None:
        self.set_header("Content-Type", content_type)
        self.content_length_ = 0
        self.content_provider_ = provider
        self.is_chunked_content_provider_ = True

    def set_file_content(self, path: str, content_type: str = "") -> None:
        self.file_content_path_ = path
        self.file_content_content_type_ = content_type


@dataclass
class Result:
    res: Optional[Response] = None
    err: Error = Error.Unknown
    request_headers: Headers = field(default_factory=Headers)

    def __bool__(self) -> bool:
        return self.res is not None

    def value(self) -> Response:
        assert self.res is not None
        return self.res

    def error(self) -> Error:
        return self.err


# =====================================================================
#  THREAD POOL
# =====================================================================


class ThreadPool:
    def __init__(self, n: int, max_n: int = 0, mqr: int = 0) -> None:
        self.base_thread_count = n
        self.max_thread_count = max_n if max_n != 0 else n
        self.max_queued_requests = mqr
        self.idle_thread_count = 0
        self.shutdown_flag = False
        self.jobs: List[Callable[[], None]] = []
        self.threads: List[threading.Thread] = []
        self.cond = threading.Condition()
        for _ in range(n):
            t = threading.Thread(target=self._worker, daemon=True)
            self.threads.append(t)
            t.start()

    def enqueue(self, fn: Callable[[], None]) -> bool:
        with self.cond:
            if self.shutdown_flag:
                return False
            if self.max_queued_requests > 0 and len(self.jobs) >= self.max_queued_requests:
                return False
            self.jobs.append(fn)
            self.cond.notify()
            return True

    def shutdown(self) -> None:
        with self.cond:
            self.shutdown_flag = True
            self.cond.notify_all()
        for t in self.threads:
            if t.is_alive():
                t.join(timeout=1.0)

    def on_idle(self) -> None:
        pass

    def _worker(self) -> None:
        while True:
            with self.cond:
                self.idle_thread_count += 1
                while not self.jobs and not self.shutdown_flag:
                    self.cond.wait()
                self.idle_thread_count -= 1
                if self.shutdown_flag and not self.jobs:
                    return
                fn = self.jobs.pop(0)
            try:
                fn()
            except Exception:
                pass


# =====================================================================
#  UTILITIES & WEBSOCKET / SSE HELPERS
# =====================================================================


def encode_uri_component(value: str) -> str:
    return urllib.parse.quote(value, safe="-_.!~*'()")


def encode_uri(value: str) -> str:
    return urllib.parse.quote(value, safe="-_.!~*'();/?:@&=+$,#")


def decode_uri_component(value: str) -> str:
    return urllib.parse.unquote(value)


def decode_uri(value: str) -> str:
    return urllib.parse.unquote(value)


def encode_path_component(component: str) -> str:
    return urllib.parse.quote(component, safe="-_.!$&'()*+,;=:@")


def decode_path_component(component: str) -> str:
    return urllib.parse.unquote(component)


def encode_query_component(component: str, space_as_plus: bool = True) -> str:
    if space_as_plus:
        return urllib.parse.quote_plus(component, safe="-_.!$'()*,;:@/?")
    return urllib.parse.quote(component, safe="-_.!$'()*,;:@/?")


def decode_query_component(component: str, plus_as_space: bool = True) -> str:
    if plus_as_space:
        return urllib.parse.unquote_plus(component)
    return urllib.parse.unquote(component)


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename.replace("\\", "/")).replace("\x00", "").strip()
    return "" if base in ("", ".", "..") else base


def append_query_params(path: str, params: Params) -> str:
    sep = "&" if "?" in path else "?"
    encoded = "&".join(
        f"{encode_query_component(k)}={encode_query_component(v)}" for k, v in params
    )
    return f"{path}{sep}{encoded}"


def make_basic_authentication_header(
    username: str, password: str, is_proxy: bool = False
) -> Tuple[str, str]:
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    key = "Proxy-Authorization" if is_proxy else "Authorization"
    return (key, f"Basic {token}")


def get_bearer_token_auth(req: Request) -> str:
    auth = req.get_header_value("Authorization")
    if auth.startswith("Bearer "):
        return auth[len("Bearer ") :]
    return ""


def websocket_accept_key(client_key: str) -> str:
    magic = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
    digest = hashlib.sha1((client_key + magic).encode("utf-8")).digest()
    return base64.b64encode(digest).decode("ascii")


def is_valid_utf8(s: str) -> bool:
    try:
        s.encode("utf-8").decode("utf-8")
        return True
    except UnicodeError:
        return False


# =====================================================================
#  SERVER & CLIENT (compatible with httplib.Server / httplib.Client)
# =====================================================================


class Matcher:
    def __init__(self, pattern: str) -> None:
        self.pattern = pattern
        self.is_path_params = "/:" in pattern
        self.param_names: List[str] = []
        self.regex: Optional[re.Pattern] = None

        if self.is_path_params:
            parts = pattern.split("/")
            regex_parts = []
            for p in parts:
                if p.startswith(":"):
                    self.param_names.append(p[1:])
                    regex_parts.append("([^/]+)")
                else:
                    regex_parts.append(re.escape(p))
            self.regex = re.compile("^" + "/".join(regex_parts) + "$")
        else:
            self.regex = re.compile("^" + pattern + "$")

    def match(self, req: Request) -> bool:
        assert self.regex is not None
        m = self.regex.match(req.path)
        if not m:
            return False
        req.matches = m
        req.path_params.clear()
        if self.is_path_params:
            for name, val in zip(self.param_names, m.groups()):
                req.path_params[name] = val
        return True


class Server:
    def __init__(self) -> None:
        self.new_task_queue: Callable[[], ThreadPool] = lambda: ThreadPool(
            CPPHTTPLIB_THREAD_POOL_COUNT, CPPHTTPLIB_THREAD_POOL_MAX_COUNT
        )
        self._get_handlers: List[Tuple[Matcher, Callable]] = []
        self._post_handlers: List[Tuple[Matcher, Callable]] = []
        self._put_handlers: List[Tuple[Matcher, Callable]] = []
        self._patch_handlers: List[Tuple[Matcher, Callable]] = []
        self._delete_handlers: List[Tuple[Matcher, Callable]] = []
        self._options_handlers: List[Tuple[Matcher, Callable]] = []
        self._base_dirs: List[Tuple[str, str, Headers]] = []
        self._mime_map: Dict[str, str] = {}
        self._default_mime = "application/octet-stream"
        self._default_headers = Headers()
        self._error_handler: Optional[Callable] = None
        self._exception_handler: Optional[Callable] = None
        self._pre_routing_handler: Optional[Callable] = None
        self._post_routing_handler: Optional[Callable] = None
        self._pre_request_handler: Optional[Callable] = None
        self._logger: Optional[Callable] = None
        self._error_logger: Optional[Callable] = None
        self._sock: Optional[socket.socket] = None
        self._running = False
        self._decommissioned = False
        self._port = -1

    def is_valid(self) -> bool:
        return True

    def Get(self, pattern: str, handler: Callable) -> "Server":
        self._get_handlers.append((Matcher(pattern), handler))
        return self

    def Post(self, pattern: str, handler: Callable) -> "Server":
        self._post_handlers.append((Matcher(pattern), handler))
        return self

    def Put(self, pattern: str, handler: Callable) -> "Server":
        self._put_handlers.append((Matcher(pattern), handler))
        return self

    def Patch(self, pattern: str, handler: Callable) -> "Server":
        self._patch_handlers.append((Matcher(pattern), handler))
        return self

    def Delete(self, pattern: str, handler: Callable) -> "Server":
        self._delete_handlers.append((Matcher(pattern), handler))
        return self

    def Options(self, pattern: str, handler: Callable) -> "Server":
        self._options_handlers.append((Matcher(pattern), handler))
        return self

    def set_base_dir(self, dir_path: str, mount_point: str = "") -> bool:
        return self.set_mount_point(mount_point or "/", dir_path)

    def set_mount_point(
        self, mount_point: str, dir_path: str, headers: Optional[Headers] = None
    ) -> bool:
        if os.path.isdir(dir_path):
            self._base_dirs.append((mount_point or "/", dir_path, headers or Headers()))
            return True
        return False

    def set_default_headers(self, headers: Headers) -> "Server":
        self._default_headers = headers
        return self

    def set_error_handler(self, handler: Callable) -> "Server":
        self._error_handler = handler
        return self

    def set_exception_handler(self, handler: Callable) -> "Server":
        self._exception_handler = handler
        return self

    def set_pre_routing_handler(self, handler: Callable) -> "Server":
        self._pre_routing_handler = handler
        return self

    def set_post_routing_handler(self, handler: Callable) -> "Server":
        self._post_routing_handler = handler
        return self

    def set_pre_request_handler(self, handler: Callable) -> "Server":
        self._pre_request_handler = handler
        return self

    def set_logger(self, logger: Callable) -> "Server":
        self._logger = logger
        return self

    def set_error_logger(self, error_logger: Callable) -> "Server":
        self._error_logger = error_logger
        return self

    def bind_to_port(self, host: str, port: int, socket_flags: int = 0) -> bool:
        return self._bind_internal(host, port) >= 0

    def bind_to_any_port(self, host: str, socket_flags: int = 0) -> int:
        return self._bind_internal(host, 0)

    def _bind_internal(self, host: str, port: int) -> int:
        if self._decommissioned:
            return -1
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        s.listen(CPPHTTPLIB_LISTEN_BACKLOG)
        s.settimeout(0.2)
        self._sock = s
        self._port = s.getsockname()[1]
        return self._port

    def listen_after_bind(self) -> bool:
        if self._decommissioned or self._sock is None:
            return False
        self._running = True
        pool = self.new_task_queue()
        try:
            while self._running and self._sock is not None:
                try:
                    conn, addr = self._sock.accept()
                except socket.timeout:
                    pool.on_idle()
                    continue
                except OSError:
                    break
                if not pool.enqueue(lambda c=conn, a=addr: self._handle_client(c, a)):
                    conn.close()
        finally:
            self._running = False
            pool.shutdown()
            if self._sock is not None:
                try:
                    self._sock.close()
                except OSError:
                    pass
                self._sock = None
        return True

    def listen(self, host: str, port: int, socket_flags: int = 0) -> bool:
        return self.bind_to_port(host, port, socket_flags) and self.listen_after_bind()

    def is_running(self) -> bool:
        return self._running

    def stop(self) -> None:
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass

    def _handle_client(self, conn: socket.socket, addr: Tuple[str, int]) -> None:
        conn.settimeout(CPPHTTPLIB_SERVER_READ_TIMEOUT_SECOND)
        try:
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                buf += chunk
                if len(buf) > CPPHTTPLIB_MAX_LINE_LENGTH:
                    return
            header_part, rest = buf.split(b"\r\n\r\n", 1)
            lines = header_part.decode("latin-1").split("\r\n")
            req_line = lines[0]
            parts = req_line.split(" ")
            if len(parts) < 3:
                return
            method, target, version = parts[0], parts[1], parts[2]

            req = Request(
                method=method,
                target=target,
                version=version,
                remote_addr=addr[0],
                remote_port=addr[1],
            )
            if "?" in target:
                raw_path, raw_query = target.split("?", 1)
                req.path = decode_path_component(raw_path)
                for pair in raw_query.split("&"):
                    if "=" in pair:
                        k, v = pair.split("=", 1)
                        req.params.append(
                            (decode_query_component(k), decode_query_component(v))
                        )
            else:
                req.path = decode_path_component(target)

            for line in lines[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    req.headers.emplace(k.strip(), v.strip())

            content_len = req.get_header_value_u64("Content-Length", 0)
            if content_len > CPPHTTPLIB_PAYLOAD_MAX_LENGTH:
                return
            body = rest
            while len(body) < content_len:
                chunk = conn.recv(min(65536, content_len - len(body)))
                if not chunk:
                    break
                body += chunk
            if len(body) < content_len:
                return
            req.body = body[:content_len].decode("utf-8", errors="replace")

            res = Response(headers=Headers(self._default_headers.items()))
            routed = self._route(req, res)
            if not routed and res.status == -1:
                res.status = StatusCode.NotFound_404

            if res.status >= 400 and self._error_handler:
                self._error_handler(req, res)

            if self._post_routing_handler:
                self._post_routing_handler(req, res)

            body_bytes = res.body.encode("utf-8")
            if not res.has_header("Content-Type") and body_bytes:
                res.set_header("Content-Type", "text/plain")
            res.headers.erase("Content-Length")
            res.set_header("Content-Length", str(len(body_bytes)))
            res.headers.erase("Connection")
            res.set_header("Connection", "close")

            out = [f"HTTP/1.1 {res.status} {status_message(res.status)}\r\n"]
            for k, v in res.headers.items():
                out.append(f"{k}: {v}\r\n")
            out.append("\r\n")
            conn.sendall("".join(out).encode("latin-1") + body_bytes)

            if self._logger:
                self._logger(req, res)
        except Exception:
            if self._error_logger:
                self._error_logger(Error.Unknown, None)
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def _route(self, req: Request, res: Response) -> bool:
        if self._pre_routing_handler:
            if self._pre_routing_handler(req, res) == "Handled":
                return True

        handlers_map = {
            "GET": self._get_handlers,
            "HEAD": self._get_handlers,
            "POST": self._post_handlers,
            "PUT": self._put_handlers,
            "PATCH": self._patch_handlers,
            "DELETE": self._delete_handlers,
            "OPTIONS": self._options_handlers,
        }
        handlers = handlers_map.get(req.method, [])
        for matcher, handler in handlers:
            if matcher.match(req):
                req.matched_route = matcher.pattern
                if self._pre_request_handler:
                    if self._pre_request_handler(req, res) == "Handled":
                        return True
                handler(req, res)
                if res.status == -1:
                    res.status = StatusCode.OK_200
                return True
        return False


class Client:
    def __init__(self, host_or_url: str, port: Optional[int] = None) -> None:
        if port is None:
            _, uc = parse_url(host_or_url)
            self.host = uc.host or host_or_url
            self.port = int(uc.port) if uc.port else (443 if uc.scheme == "https" else 80)
            self.is_ssl = uc.scheme == "https"
        else:
            self.host = host_or_url
            self.port = port
            self.is_ssl = False

        self.default_headers = Headers()
        self.connection_timeout = float(CPPHTTPLIB_CONNECTION_TIMEOUT_SECOND)
        self.read_timeout = float(CPPHTTPLIB_CLIENT_READ_TIMEOUT_SECOND)
        self.write_timeout = float(CPPHTTPLIB_CLIENT_WRITE_TIMEOUT_SECOND)
        self.follow_location = False
        self.keep_alive = False
        self.proxy_host = ""
        self.proxy_port = -1
        self.verify_ssl = True

    def is_valid(self) -> bool:
        return bool(self.host)

    def set_connection_timeout(self, sec: int, usec: int = 0) -> None:
        self.connection_timeout = sec + usec / 1_000_000.0

    def set_read_timeout(self, sec: int, usec: int = 0) -> None:
        self.read_timeout = sec + usec / 1_000_000.0

    def set_write_timeout(self, sec: int, usec: int = 0) -> None:
        self.write_timeout = sec + usec / 1_000_000.0

    def set_default_headers(self, headers: Headers) -> None:
        self.default_headers = headers

    def set_follow_location(self, on: bool) -> None:
        self.follow_location = on

    def set_keep_alive(self, on: bool) -> None:
        self.keep_alive = on

    def set_proxy(self, host: str, port: int) -> None:
        self.proxy_host = host
        self.proxy_port = port

    def enable_server_certificate_verification(self, enabled: bool) -> None:
        self.verify_ssl = enabled

    def stop(self) -> None:
        pass

    def _request(
        self,
        method: str,
        path: str,
        headers: Optional[Headers] = None,
        body: str = "",
        content_type: str = "",
    ) -> Result:
        req_headers = Headers(self.default_headers.items())
        if headers:
            for k, v in headers.items():
                req_headers.emplace(k, v)
        if content_type and req_headers.find("Content-Type") is None:
            req_headers.emplace("Content-Type", content_type)

        hdr_dict = {k: v for k, v in req_headers.items()}
        body_bytes = body.encode("utf-8") if body else b""
        if body_bytes and "Content-Length" not in {k.lower() for k in hdr_dict}:
            hdr_dict["Content-Length"] = str(len(body_bytes))

        try:
            if self.is_ssl:
                ctx = ssl.create_default_context()
                if not self.verify_ssl:
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                conn = http.client.HTTPSConnection(
                    self.host, self.port, timeout=self.read_timeout, context=ctx
                )
            else:
                conn = http.client.HTTPConnection(
                    self.host, self.port, timeout=self.read_timeout
                )
            conn.request(method, path, body=body_bytes or None, headers=hdr_dict)
            resp = conn.getresponse()
            raw_body = resp.read().decode("utf-8", errors="replace")
            res = Response(
                version=f"HTTP/{resp.version // 10}.{resp.version % 10}",
                status=resp.status,
                reason=resp.reason,
                body=raw_body,
            )
            for k, v in resp.getheaders():
                res.headers.emplace(k, v)
            conn.close()
            return Result(res=res, err=Error.Success, request_headers=req_headers)
        except (TimeoutError, socket.timeout):
            return Result(res=None, err=Error.Timeout, request_headers=req_headers)
        except OSError:
            return Result(res=None, err=Error.Connection, request_headers=req_headers)

    def Get(self, path: str, headers: Optional[Headers] = None) -> Result:
        return self._request("GET", path, headers=headers)

    def Head(self, path: str, headers: Optional[Headers] = None) -> Result:
        return self._request("HEAD", path, headers=headers)

    def Post(
        self,
        path: str,
        body: str = "",
        content_type: str = "",
        headers: Optional[Headers] = None,
    ) -> Result:
        return self._request("POST", path, headers=headers, body=body, content_type=content_type)

    def Put(
        self,
        path: str,
        body: str = "",
        content_type: str = "",
        headers: Optional[Headers] = None,
    ) -> Result:
        return self._request("PUT", path, headers=headers, body=body, content_type=content_type)

    def Patch(
        self,
        path: str,
        body: str = "",
        content_type: str = "",
        headers: Optional[Headers] = None,
    ) -> Result:
        return self._request("PATCH", path, headers=headers, body=body, content_type=content_type)

    def Delete(
        self,
        path: str,
        body: str = "",
        content_type: str = "",
        headers: Optional[Headers] = None,
    ) -> Result:
        return self._request("DELETE", path, headers=headers, body=body, content_type=content_type)

    def Options(self, path: str, headers: Optional[Headers] = None) -> Result:
        return self._request("OPTIONS", path, headers=headers)