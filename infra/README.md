# Infra

Local development and deployment manifests.

## Expected local stack
- Postgres + PostGIS
- S3-compatible object storage (LocalStack in compose — see the note in
  `docker-compose.yml`; MinIO removed their public Docker images, so local
  dev uses LocalStack 3.x's S3 API with the same bucket/presign contract)
- API + worker
- Web portal
- Mobile app via Expo dev tooling
