# permit-langflow

> [!IMPORTANT]
> **This repository has moved to [permitio/integrations](https://github.com/permitio/integrations/tree/main/permit-langflow).** It is archived and gets no
> more updates. The package is still called `permit-langflow`, and new versions are released from the
> `permit-langflow` folder there. Open issues and pull requests in
> [permitio/integrations](https://github.com/permitio/integrations).

[Permit.io](https://www.permit.io) access control components for [Langflow](https://www.langflow.org):

| Component         | What it does                                                                              | Permit call                                               |
| ----------------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| JWT Validator     | Verifies an RS256 JWT against a JWKS endpoint and outputs its `sub` claim as the user key | none                                                      |
| Permissions Check | Asks the PDP whether the user may do an action on a resource; Allowed and Denied outputs  | `permit.check()`                                          |
| Data Protection   | Keeps the resource IDs the user may do an action on                                       | `permit.bulk_check()`, or `permit.get_user_permissions()` |

Docs: [Secure a Langflow app with Permit.io](https://docs.permit.io/ai-security/integrations/langflow).
For the flight-booking example, with flows, a policy and Docker Compose, that installs this
package, see
[permitio/examples/ai-langflow-tutorial](https://github.com/permitio/examples/tree/main/ai-langflow-tutorial).
For a RAG demo, see
[permitio/examples/ai-langflow-rag-demo](https://github.com/permitio/examples/tree/main/ai-langflow-rag-demo).

## Install

Install it into the Python environment Langflow runs in:

```
pip install permit-langflow
```

It needs Python 3.11.5 or later and Langflow 1.12.10 or later, except 1.13.0 (it imports from `lfx`, Langflow's
component library).

## Load the components in Langflow

Langflow loads custom components from the folders on `LANGFLOW_COMPONENTS_PATH`.
`python -m permit_langflow` prints the package's folder:

```
LANGFLOW_COMPONENTS_PATH="$(python -m permit_langflow)" langflow run
```

Langflow then lists **JWT Validator**, **Permissions Check** and **Data Protection** under
**permit**. To keep other custom components, add the folder to the list (separated by `:` on
Linux and macOS).

To fill the API Key fields from the environment, set `PERMIT_API_KEY` and
`LANGFLOW_VARIABLES_TO_GET_FROM_ENVIRONMENT=PERMIT_API_KEY`: the API Key fields name the Langflow
global variable `PERMIT_API_KEY` by default. **PDP URL** defaults to `PERMIT_PDP_URL`, or
`http://localhost:7766`; **JWKS URL** defaults to `PERMIT_JWKS_URL`, or
`http://localhost:8080/jwks.json`.

The policies that use attribute-based (ABAC) rules need a local PDP; the Cloud PDP does not
evaluate them:

```
docker run -p 127.0.0.1:7766:7000 --env PDP_API_KEY=<your key> permitio/pdp-v2:0.9.16
```

The classes can also be imported to build flows in code:

```python
from permit_langflow import (
    DataProtectionComponent,
    JWTValidatorComponent,
    PermissionsCheckComponent,
)
```

## The components

### JWT Validator

| Input     | Display name | Description                                                                |
| --------- | ------------ | -------------------------------------------------------------------------- |
| jwt_token | JWT Token    | The JWT to verify. RS256 only; it needs a `kid` header and a `sub` claim.  |
| jwks_url  | JWKS URL     | The JWKS endpoint, for example `https://<your-idp>/.well-known/jwks.json`. |

Output **User ID** (`user_id`): the token's `sub` claim. It verifies the signature with the key
whose `kid` the token names, and the expiry when the token has one. A token that fails raises a
`ValueError` that names the reason, and the flow stops.

### Permissions Check

| Input    | Display name | Description                                                  |
| -------- | ------------ | ------------------------------------------------------------ |
| user_key | User ID      | The user key, usually from JWT Validator.                    |
| action   | Action       | The action, for example `search`.                            |
| resource | Resource     | A resource type (`flight`) or an instance (`flight:fl-100`). |
| tenant   | Tenant       | Optional tenant key. Empty: the default tenant.              |
| pdp_url  | PDP URL      | The PDP's URL.                                               |
| api_key  | API Key      | The environment API key the PDP is connected to.             |

Outputs **Allowed** (`Permission granted for <user> to <action> on <resource>`, empty when denied)
and **Denied** (`Permission denied for <user> to <action> on <resource>`, empty when allowed).
Both read one `permit.check()` per run. A PDP that cannot be reached raises an error instead of
answering as a denial.

Permissions Check emits text, not a boolean. To branch on it, connect **Allowed** to an If-Else
with **Operator** `contains` and **Match Text** `Permission granted`.

### Data Protection

| Input         | Display name  | Description                                        |
| ------------- | ------------- | -------------------------------------------------- |
| user_key      | User ID       | The user key, usually from JWT Validator.          |
| action        | Action        | The action, for example `read`.                    |
| resource_type | Resource Type | The resource type, for example `document`.         |
| filter_ids    | Filter IDs    | Resource keys to check, a list or comma-separated. |
| pdp_url       | PDP URL       | The PDP's URL.                                     |
| api_key       | API Key       | The environment API key the PDP is connected to.   |

Output **Allowed IDs** (`allowed_ids`): the keys the user may do the action on, comma-separated.
With Filter IDs it checks those keys in one `permit.bulk_check()`, which evaluates every kind of
rule. Without, it lists the instances from `permit.get_user_permissions()`, which only covers what
the user's roles reach (RBAC and ReBAC): an ABAC policy needs Filter IDs.

## Upgrading from 0.2.0

0.2.1 raises the minimums, so that no allowed install has a known vulnerability:

- Langflow (`lfx`) 1.12.10 or later, except 1.13.0. Older releases cap pillow, filelock and
  setuptools below their fixed versions.
- Python 3.11.5 or later. The fixed soupsieve releases need it.

The components themselves are unchanged.

## Upgrading from 0.1.0

The 0.1.0 wheel on PyPI held no modules, so nothing imported from it. If you copied the
components from this repository instead, 0.2.0 changes:

- Langflow 1.10.3 or later, Python 3.11 or later, and Permit SDK 3. The components import from
  `lfx`, not `langflow`.
- Permissions Check and Data Protection take the user in `user_key` (display name still
  **User ID**). On a Langflow component, `self.user_id` is the signed-in Langflow user, so the
  old `user_id` input never reached the PDP.
- The components' type names are `PermitJWTValidator`, `PermitPermissionsCheck` and
  `PermitDataProtection`. Flows saved with 0.1.0 need the components put in again.
- Data Protection outputs a comma-separated string instead of a list.
- JWT Validator raises `ValueError` for every token it rejects.
- PDP URL defaults to `PERMIT_PDP_URL` or `http://localhost:7766` instead of the Cloud PDP.

## Development

See [Development](CONTRIBUTING.md#development) in CONTRIBUTING.md for setup, linting and tests.

The tests run each component against a real JWKS server and real RS256 tokens, with the Permit
SDK mocked, and load the components folder the way Langflow does.

## Release

See [Releasing](CONTRIBUTING.md#releasing) in CONTRIBUTING.md.

## License

MIT
