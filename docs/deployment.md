# Deployment on aaPanel / Linux

The application is designed to run with Docker Compose on a Linux server. A domain is not required.

## 1. Install Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
sudo systemctl enable --now docker
docker compose version
```

In aaPanel, you can also install Docker from the App Store if that package is available on the server.

## 2. Copy the project

Upload `telugu-tech-shorts-ai` to the server, for example `/www/wwwroot/telugu-tech-shorts-ai`.

## 3. Environment

```bash
cp .env.example .env
```

Replace every `CHANGE_ME` value and `SERVER_IP`.

Generate secrets:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set:

- `PUBLIC_BASE_URL=http://SERVER_IP:8080`
- `CORS_ORIGINS=http://SERVER_IP:8080`
- `YOUTUBE_REDIRECT_URI=http://SERVER_IP:8080/api/v1/youtube/callback`
- `OLLAMA_BASE_URL=http://host.docker.internal:11434` if Ollama runs on the host
- or enable the optional container with profile `ollama` and set `OLLAMA_BASE_URL=http://ollama:11434`

## 4. Start

```bash
docker compose up -d --build
```

Optional local Ollama container:

```bash
docker compose --profile ollama up -d
docker compose exec ollama ollama pull llama3.1
```

If you use host Ollama, keep it listening on an address reachable from Docker. Do not expose MongoDB.

## 5. Create the administrator

```bash
docker compose exec backend python -m app.cli create-admin
```

The command asks for email and password. There is no default password.

## 6. Open the website

```
http://SERVER_IP:8080
```

MongoDB stays on the internal Docker network only.

## 7. HTTPS later

When a domain is available:

1. Point DNS to the server.
2. In aaPanel, create a site and reverse proxy it to `127.0.0.1:8080`.
3. Issue a Let's Encrypt certificate.
4. Update `.env`:
   - `PUBLIC_BASE_URL=https://your.domain`
   - `CORS_ORIGINS=https://your.domain`
   - `YOUTUBE_REDIRECT_URI=https://your.domain/api/v1/youtube/callback`
   - `COOKIE_SECURE=true`
5. Add the new redirect URI in Google Cloud Console.
6. Restart with `docker compose up -d`.

See `deployment/nginx/https.conf.example` for a host Nginx sample.

## 8. Backup and restore

```bash
bash deployment/backup/backup.sh
bash deployment/backup/restore.sh
```

Backups include MongoDB dumps and are stored under `storage/backups`. Generated videos remain on the host-mounted `storage/` directory.

## 9. Updates

```bash
git pull
docker compose up -d --build
```

## 10. Logs and health

```bash
docker compose ps
docker compose logs -f --tail=200
curl http://127.0.0.1:8080/api/v1/health
```

## Notes

- Edge TTS requires outbound internet access. Availability is not guaranteed.
- The worker renders 1080x1920 video with FFmpeg. CPU-only servers work, but generation is slower without a GPU.
- Ollama does not require a GPU. Use a smaller model if RAM is limited.
- Do not commit `.env`, OAuth tokens, or database passwords.
