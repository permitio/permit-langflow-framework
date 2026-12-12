from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from permit_langflow import JWTValidatorComponent
from tests.conftest import KEY_ID, JwksServer


def validator(token: str, jwks_url: str) -> Any:
    component = JWTValidatorComponent()
    component.set(jwt_token=token, jwks_url=jwks_url)
    return component


def test_valid_token_gives_the_sub_claim(
    jwks_server: JwksServer, make_token: Callable[..., str]
) -> None:
    component = validator(make_token({'sub': 'user-001'}), jwks_server.url)

    assert component.validate_auth().text == 'user-001'


def test_surrounding_whitespace_is_ignored(
    jwks_server: JwksServer, make_token: Callable[..., str]
) -> None:
    component = validator(f'  {make_token()}\n', jwks_server.url)

    assert component.validate_auth().text == 'user-001'


def test_expired_token_is_rejected(jwks_server: JwksServer, make_token: Callable[..., str]) -> None:
    expired = datetime.now(tz=UTC) - timedelta(minutes=5)
    component = validator(make_token({'sub': 'user-001', 'exp': expired}), jwks_server.url)

    with pytest.raises(ValueError, match='Signature has expired'):
        component.validate_auth()


def test_token_without_sub_is_rejected(
    jwks_server: JwksServer, make_token: Callable[..., str]
) -> None:
    component = validator(make_token({'name': 'no subject'}), jwks_server.url)

    with pytest.raises(ValueError, match='"sub"'):
        component.validate_auth()


def test_token_signed_by_another_key_is_rejected(
    jwks_server: JwksServer, make_token: Callable[..., str]
) -> None:
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    component = validator(make_token(key=other_key), jwks_server.url)

    with pytest.raises(ValueError, match='Signature verification failed'):
        component.validate_auth()


def test_token_with_an_unknown_kid_is_rejected(
    jwks_server: JwksServer, make_token: Callable[..., str]
) -> None:
    component = validator(make_token(kid='rotated-away'), jwks_server.url)

    with pytest.raises(ValueError, match='No key for this token'):
        component.validate_auth()


def test_hs256_token_is_rejected(jwks_server: JwksServer) -> None:
    token = jwt.encode(
        {'sub': 'user-001'},
        'a-shared-secret-of-at-least-32-bytes',
        algorithm='HS256',
        headers={'kid': KEY_ID},
    )
    component = validator(token, jwks_server.url)

    with pytest.raises(ValueError, match='JWT validation failed'):
        component.validate_auth()


def test_malformed_token_is_rejected(jwks_server: JwksServer) -> None:
    component = validator('not-a-jwt', jwks_server.url)

    with pytest.raises(ValueError, match='JWT validation failed: Not enough segments'):
        component.validate_auth()


def test_unreachable_jwks_is_reported(unused_url: str, make_token: Callable[..., str]) -> None:
    component = validator(make_token(), unused_url)

    with pytest.raises(ValueError, match='No key for this token in the JWKS at'):
        component.validate_auth()
