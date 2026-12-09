# Changelog

## v0.20.0-ems2

- Add optional discrete thermal electrical power levels, preserving minimum compressor on-time, thermal ceiling, and discrete constraints in relaxed solves.
- Keep continuous modulation as the default. Preserve ems1 for rollback.

## v0.20.0-ems1

- Port fleet direction exclusivity and heat-topology minimum on-time to upstream 0.20.0.
- Retain the upstream private state, signed models and browser guards; expose optional host and framing settings.
- Require isolated API and storage smoke tests before any publication. Preserve the existing release for rollback.

## v0.18.10-ems1

- Update the isolated test app to upstream EMHASS 0.18.10.
- Retain the opt-in minimum on-time for heat-topology sources.
- Add optional battery fleet direction exclusivity. The default is `false`.
- Support bearer-token authentication on host port 5001 and use the upstream dedicated Supervisor ingress listener on internal port 8099.
- Start Gunicorn with the dependencies already installed in the image, including on networks without access to PyPI.
