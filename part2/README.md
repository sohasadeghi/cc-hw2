# Lab Queue (Part 2)

Python lab-queue service with a shared volume, nginx reverse proxy, and three app replicas.

## Run tests

```bash
cd part2
python -m pip install -r requirements-dev.txt
pytest
```

## Single-replica smoke (optional)

You can temporarily publish `8000:8000` on `app` for a one-replica check. The checked-in `compose.yaml` is the final three-replica layout behind the proxy.

## Start three replicas behind nginx

```bash
cd part2
cp .env.example .env   # if needed
docker compose up -d --build --scale app=3
docker compose ps
```

After scaling, reload nginx so it rediscovers upstreams:

```bash
docker compose exec proxy nginx -s reload
```

Health / join / next (replace the port if `APP_PORT` is not 8000):

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/join -H 'Content-Type: application/json' -d '{"name":"Ali"}'
curl -X POST http://localhost:8000/next
```

## Concurrent join experiment

Use an empty queue only:

```bash
python tools/concurrent_join.py --url http://localhost:8000 --drain
```

## Stop

```bash
docker compose down
# keep the named volume (queue-data) unless you intentionally want a wipe:
# docker compose down -v
```
