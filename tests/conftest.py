import json
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

KEY_ID = 'test-key'


def jwks_for(key: rsa.RSAPrivateKey) -> dict[str, list[dict[str, str]]]:
    """A JWKS holding the public half of `key`, under `KEY_ID`."""
    jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update({'kid': KEY_ID, 'alg': 'RS256', 'use': 'sig'})
    return {'keys': [jwk]}


@dataclass
class JwksServer:
    """A JWKS endpoint on localhost that serves whatever `jwks` holds."""

    url: str
    jwks: dict[str, Any]


@pytest.fixture(scope='session')
def signing_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def jwks_server(signing_key: rsa.RSAPrivateKey) -> Iterator[JwksServer]:
    state = JwksServer(url='', jwks=jwks_for(signing_key))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = json.dumps(state.jwks).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.url = f'http://127.0.0.1:{server.server_address[1]}/jwks.json'
    yield state
    server.shutdown()
    server.server_close()
    thread.join()


@pytest.fixture
def unused_url() -> str:
    """A URL nothing listens on."""
    server = ThreadingHTTPServer(('127.0.0.1', 0), BaseHTTPRequestHandler)
    port = server.server_address[1]
    server.server_close()
    return f'http://127.0.0.1:{port}/jwks.json'


@pytest.fixture
def make_token(signing_key: rsa.RSAPrivateKey) -> Callable[..., str]:
    def make(
        claims: dict[str, Any] | None = None,
        *,
        key: rsa.RSAPrivateKey | None = None,
        kid: str = KEY_ID,
    ) -> str:
        payload = {'sub': 'user-001'} if claims is None else claims
        return jwt.encode(payload, key or signing_key, algorithm='RS256', headers={'kid': kid})

    return make
