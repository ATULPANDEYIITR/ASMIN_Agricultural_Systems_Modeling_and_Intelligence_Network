# Deployment guide

## Local development

Run from the repository root with Python 3.11+:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
asmin serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The default bind is loopback so the development server is not exposed to other machines on the network.

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Environment

`ASMIN_HOST` and `ASMIN_PORT` provide default bind settings. Command-line arguments override them. The application does not parse `.env` files itself; load them through your shell, process manager, or container platform.

The example configuration is in the repository root as `.env.example`.

## Docker

Build:

```bash
docker build -t asmin:local .
```

Run:

```bash
docker run --rm --name asmin-local -p 127.0.0.1:8000:8000 asmin:local
```

The image:
- Uses the Python 3.13 slim base image.
- Installs no additional Python packages.
- Runs as the unprivileged `asmin` user.
- Binds inside the container to `0.0.0.0:8000`.
- Defines a health check against `/api/health`.

To reach the service from another container on a private Docker network, use the service/container DNS name and port 8000. Publish a host port only where required.

## Production exposure

The built-in HTTP server is intentionally small and has no user authentication, TLS termination, rate limiting, or multi-tenant isolation. Do not publish it directly to the public internet.

For a shared deployment:
1. Place it behind a maintained reverse proxy or application gateway.
2. Terminate TLS at the gateway.
3. Require authentication and authorization at the gateway.
4. Restrict inbound network access to trusted clients.
5. Apply request-rate and connection limits.
6. Configure process supervision, health monitoring, and log retention.
7. Keep the container image and Python base image updated.

The project repository did not include a cloud account, hosting configuration, or deployment credentials. No external deployment has been performed or is implied.
