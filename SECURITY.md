# Security policy

## Reporting a security issue

Report security issues in permit-langflow privately, through GitHub's private reporting: open
<https://github.com/permitio/permit-langflow-framework/security/advisories/new> (the
**Security** tab of this repository, then **Report a vulnerability**). Please don't open a
public issue, pull request or discussion for it.

Include what you can of:

- the permit-langflow version, and your Python, lfx and Langflow versions;
- the component (JWT Validator, Permissions Check or Data Protection) and the inputs that
  matter (leave out the API key, tokens and other secrets);
- the steps that show the issue, and what they lead to.

The maintainers follow up in the report, and may ask you there for more detail. When a reported
issue is confirmed, its fix is released, and a GitHub security advisory for it is published
with the release that has the fix. Please keep the issue private until then.

## Supported versions

Bug fixes, security fixes and new features go to the latest minor version only. A security fix
can raise the minimum lfx or Python version, as 0.2.1 did.

| Version | Supported |
| ------- | --------- |
| 0.2.x   | Yes       |
| < 0.2   | No        |

## Scope

This policy covers the `permit-langflow` package, the code in this repository. Report an issue
in one of these in its own repository instead:

- Langflow and lfx: <https://github.com/langflow-ai/langflow/security>;
- the permit Python SDK: <https://github.com/permitio/permit-python/security/advisories/new>;
- the PDP: <https://github.com/permitio/PDP/security/advisories/new>.

For an issue in the Permit cloud service (the Permit API, the Permit app and Elements), or when
you are not sure where the issue is, report it here.

## Verifying a release

Releases are uploaded to PyPI by this repository's `.github/workflows/pypi-release.yml`, through
PyPI [trusted publishing][trusted], which uses no PyPI token. The wheel and the sdist each carry
a [PEP 740][pep740] attestation, signed in that workflow, which names the repository and the
workflow that published them. To check one with [pypi-attestations][pypi-attestations]:

```sh
uvx pypi-attestations verify pypi --repository https://github.com/permitio/permit-langflow-framework \
  pypi:permit_langflow-0.2.0-py3-none-any.whl
```

It prints `OK: permit_langflow-0.2.0-py3-none-any.whl` when the file matches.

## Dependency advisories

permit-langflow's runtime dependencies (lfx, permit and pyjwt) are open ranges, so your
installer picks their releases. CI audits them with pip-audit, both as locked in `uv.lock` and
at the lowest releases the ranges allow, on Python 3.11.5 and 3.14: on every pull request, every
week, and before each release. The release workflow does not publish while either audit finds an
advisory. The usual fix is a higher floor in the next release. An advisory with no fixed release
is ignored in [`.github/scripts/audit-deps.sh`][audit], with the reason.

To clear a dependency advisory before the next permit-langflow release, install the dependency's
fixed release yourself, if permit-langflow's ranges allow it. Dependency advisories are public
already, so when permit-langflow's requirements block the fixed release, open a regular issue.

## Using the components securely

- Permissions Check and Data Protection send the Permit API key to the PDP with every check.
  Keep the key in a Langflow global variable or the environment, not in a saved flow. The
  default PDP URL, `http://localhost:7766`, is plain HTTP: reach a PDP on another host over
  HTTPS.
- JWT Validator accepts only RS256 tokens that carry a `sub` claim, and fetches the signing keys
  from the JWKS URL. Serve the JWKS over HTTPS: whoever can change it can sign tokens the
  component accepts. The default, `http://localhost:8080/jwks.json`, is for local development.
- A flow is only as strict as its wiring: route the Permissions Check result so that a denied
  check stops the flow, and filter records with Data Protection's IDs before they reach the
  model.

[trusted]: https://docs.pypi.org/trusted-publishers/
[pep740]: https://peps.python.org/pep-0740/
[pypi-attestations]: https://github.com/pypi/pypi-attestations
[audit]: https://github.com/permitio/permit-langflow-framework/blob/main/.github/scripts/audit-deps.sh
