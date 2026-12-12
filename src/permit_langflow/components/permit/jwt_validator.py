"""Langflow component: verifies an RS256 JWT against a JWKS endpoint and outputs its `sub` claim.

Langflow loads each component file on its own, so this file imports nothing from its neighbours.
"""

import os

import jwt
from lfx.custom.custom_component.component import Component
from lfx.io import MessageTextInput, Output
from lfx.schema.message import Message

DEFAULT_JWKS_URL = os.environ.get('PERMIT_JWKS_URL', 'http://localhost:8080/jwks.json')


class JWTValidatorComponent(Component):
    """Verifies a JWT's RS256 signature with the key whose `kid` the token names."""

    display_name = 'JWT Validator'
    description = 'Verifies a JWT against a JWKS endpoint and outputs the user key (sub claim).'
    icon = 'lock'
    name = 'PermitJWTValidator'

    inputs = [  # noqa: RUF012 (Langflow reads these class attributes)
        MessageTextInput(
            name='jwt_token',
            display_name='JWT Token',
            required=True,
            info='The JSON Web Token to verify (RFC 7519), signed with RS256.',
        ),
        MessageTextInput(
            name='jwks_url',
            display_name='JWKS URL',
            required=True,
            value=DEFAULT_JWKS_URL,
            info='URL of the JSON Web Key Set that holds the public key of the token.',
        ),
    ]
    outputs = [  # noqa: RUF012 (Langflow reads these class attributes)
        Output(display_name='User ID', name='user_id', method='validate_auth'),
    ]

    def validate_auth(self) -> Message:
        """Verify the token and return its `sub` claim.

        Raises:
            ValueError: When the token is malformed, expired, signed by a key the JWKS does not
                hold, or has no `sub` claim, or when the JWKS cannot be fetched.
        """
        token = str(self.jwt_token).strip()
        try:
            signing_key = jwt.PyJWKClient(self.jwks_url, timeout=10).get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token, signing_key, algorithms=['RS256'], options={'require': ['sub']}
            )
        except jwt.PyJWKClientError as e:
            msg = f'No key for this token in the JWKS at {self.jwks_url}: {e}'
            raise ValueError(msg) from e
        except jwt.PyJWTError as e:
            msg = f'JWT validation failed: {e}'
            raise ValueError(msg) from e
        user_id = str(claims['sub'])
        self.status = user_id
        return Message(text=user_id)
