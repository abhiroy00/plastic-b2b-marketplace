# Environment Variables

Local development: copy `.env.example` → `.env` (never committed). Production: `/srv/plastic/.env`, root-owned, mode 600, validated by `scripts/deployment/validate-env.sh`. Template: `.env.production.example`. **No real values appear in this repository.**

## Django / security
| Variable | Required (prod) | Default (dev) | Notes |
|---|---|---|---|
| `APP_ENV` | yes (`production`) | `development` | Gates dev-only commands (`seed_dev_users`) |
| `DJANGO_SETTINGS_MODULE` | set by image | `config.settings.development` | `production`/`testing` also exist |
| `DJANGO_SECRET_KEY` | **yes** | insecure dev key | ≥ 50 chars; production refuses weak/default values. Also signs JWTs - rotating it logs everyone out |
| `DJANGO_ALLOWED_HOSTS` | derived from `PUBLIC_HOST` + `backend` | `localhost,127.0.0.1` | `*` rejected in production |
| `CSRF_TRUSTED_ORIGINS` | **yes** (https) | `http://localhost:5173` | |
| `CORS_ALLOWED_ORIGINS` | yes (https; usually same as above) | `http://localhost:5173` | App is same-origin; keep minimal |
| `SECURE_SSL_REDIRECT` | no | - | default true in production |
| `DJANGO_ADMIN_ENABLED` / `DJANGO_ADMIN_URL` | no | on in dev / `internal-admin/` | Nginx blocks `/internal-admin/` externally by default |
| `TIME_ZONE`, `PLATFORM_DEFAULT_CURRENCY` | no | `Asia/Kolkata`, `INR` | |
| `LOG_LEVEL` | no | `INFO` | |
| `NUM_PROXIES` | set in production settings (=1) | 0 | Trusted proxy hops for client-IP resolution |
| `THROTTLE_ANON/USER/LOGIN/OTP` | no | 60/min, 240/min, 10/min, 5/min | DRF rate strings |
| `LOGIN_MAX_FAILED_ATTEMPTS`, `LOGIN_LOCKOUT_SECONDS` | no | 5, 900 | |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | no | 15, 7 | |
| `UPLOAD_MAX_BYTES` | no | 10 MiB | Keep Nginx `client_max_body_size` ≥ this |

## Data stores
| Variable | Required | Notes |
|---|---|---|
| `DB_NAME`, `DB_USER` | no (defaults `plastic_b2b`, `plastic`) | |
| `DB_PASSWORD` | **yes** | Placeholder detection in `validate-env.sh` |
| `DB_HOST`, `DB_PORT` | set by compose (`postgres`, 5432) | |
| `DB_CONN_MAX_AGE`, `DB_STATEMENT_TIMEOUT_MS` | no | 60 s, 30000 ms |
| `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | set by compose | DB 0 cache / 1 broker / 2 results |
| `CELERY_CONCURRENCY` | no | default 2 |
| `DATA_DIR` | no | default `/srv/plastic/data` (encrypted EBS mount) |

## Email / providers
| Variable | Notes |
|---|---|
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Console backend by default; SMTP/SES for production |
| `FEATURE_SMS_NOTIFICATIONS`, `FEATURE_SMS_OTP`, `FEATURE_WHATSAPP`, `FEATURE_RAZORPAY`, `FEATURE_REALTIME_MESSAGING` | All `false`; provider credentials will be added with their phases |

## Deployment
| Variable | Where | Notes |
|---|---|---|
| `PUBLIC_HOST` | server `.env`, GitHub env var | Domain name; Nginx `SERVER_NAME` |
| `BACKEND_IMAGE`, `EDGE_IMAGE` | set by `deploy.sh` from `releases/*.env` | Immutable digest references |
| `BACKUP_S3_URI`, `BACKUP_DIR`, `RETENTION_DAYS` | optional (server) | Off-instance backup / retention |
| `GRAFANA_ADMIN_PASSWORD` | required only with `monitoring` profile | |
| `LETSENCRYPT_STAGING` | `setup-https.sh` | `1` for test certificates |

## GitHub
| Name | Kind | Scope |
|---|---|---|
| `PRODUCTION_DEPLOY_ENABLED` | repo variable | gate; absent = disabled |
| `AWS_DEPLOY_ROLE_ARN`, `AWS_REGION`, `EC2_INSTANCE_ID`, `DEPLOY_BUCKET`, `PUBLIC_HOST` | `production` environment variables | |
| *(no secrets)* | - | AWS via OIDC; GHCR via `GITHUB_TOKEN` (push) and SSM token (pull) |

## Frontend
`VITE_API_PROXY` (dev only, default `http://127.0.0.1:8000`). The production bundle contains no environment-specific values and no secrets.

## Load testing
`LOAD_TEST_EMAIL`, `LOAD_TEST_PASSWORD` - synthetic dev account only.
