# LoreLab: 3-tier DevOps project (CSC418 Final-Term Lab)

**Student:** Rida Noor (FA23-BSE-163) · **Course:** DevOps for Cloud Computing (CSC418) · **Instructor:** Dr. M. Hasanain Ch

LoreLab is a fantasy-universe creator (the mid-term project), now split into three tiers:

```
Browser ──► frontend (nginx, HTML/CSS/JS) ──/api/──► backend (Flask REST API) ──SQL──► database (PostgreSQL)
            port 8080 (Compose) / 30080 (Kubernetes)    port 5000, private            port 5432, private
```

| Folder | What it is |
|---|---|
| `frontend/` | Static website (index.html, world.html, app.js, style.css), nginx config, Dockerfile (Node build stage + nginx), unit tests |
| `backend/` | Flask JSON API (`app.py`), Dockerfile, pytest tests |
| `database/` | Dockerfile (PostgreSQL 16) + `init.sql` (tables + one example world) |
| `docker-compose.yml` | Starts all three, common network `lorelab-net`, named volume `lorelab_db_data` |
| `.github/workflows/ci-cd.yml` | GitHub Actions: build → tests → Docker build/push → deploy to Kubernetes → Selenium |
| `k8s/` | Kubernetes manifests (namespace, secret, database + PVC, backend, frontend NodePort 30080) + `kustomization.yaml` |
| `selenium/` | 6 Selenium test cases |

### API
| Method | Path | Does |
|---|---|---|
| GET | `/api/health` | `{"status":"healthy","database":"connected"}` (proves backend → database) |
| GET / POST | `/api/worlds` | list / create worlds |
| GET | `/api/worlds/<id>` | one world with its characters, locations, artifacts |
| POST | `/api/worlds/<id>/characters` · `/locations` · `/artifacts` | add to a world |

---

## What you need (Windows)
1. **Docker Desktop**, then *Settings → Kubernetes → Enable Kubernetes* (choose **kubeadm** if asked) → *Apply & restart*. Wait until both Docker and Kubernetes are green.
2. **Git**, **Python 3.12+**, **Google Chrome**.
3. A **Docker Hub** account and a **GitHub** account.

Open **Command Prompt** in the `LoreLab` folder for every step below.

## Section A: Docker (screenshots: Dockerfiles, compose file, running containers)
```bat
docker compose up -d --build
docker compose ps
docker images
docker network inspect lorelab-net
docker volume inspect lorelab_db_data
curl http://localhost:8080/api/health
```
Open **http://localhost:8080**, create a world and a character.
**Persistence test:** `docker compose down` (no `-v`!) then `docker compose up -d` → the world is still there.
Stop: `docker compose down`.

## Section B: CI/CD (screenshot: Actions run with all 4 stages green)
1. Docker Hub → *Account settings → Personal access tokens → Generate* (Read & Write). Copy it.
2. Create a GitHub repository (e.g. `lorelab-devops`), then:
   ```bat
   git init
   git add .
   git commit -m "LoreLab 3-tier DevOps project"
   git branch -M main
   git remote add origin https://github.com/<your-github-user>/lorelab-devops.git
   git push -u origin main
   ```
3. GitHub repo → *Settings → Secrets and variables → Actions → New repository secret*:
   `DOCKERHUB_USERNAME` = your Docker Hub user name, `DOCKERHUB_TOKEN` = the token.
4. *Actions* tab → **LoreLab CI/CD** → *Run workflow* (or push any change). Wait until all 4 jobs are green.
   It runs on every **push** and **pull request** to `main` (Task B2). Screenshot the run page.
5. Docker Hub now shows `lorelab-frontend`, `lorelab-backend`, `lorelab-database` (screenshot).

## Section C: Kubernetes on Docker Desktop (screenshots: get pods, get svc, the app)
1. In `k8s\kustomization.yaml` replace the three `your-dockerhub-username` with your Docker Hub user name.
2. Run:
   ```bat
   kubectl config use-context docker-desktop
   kubectl get nodes
   kubectl apply -k k8s
   kubectl -n lorelab get pods -w
   ```
   (wait until all 5 pods say `Running` and `1/1`, then press Ctrl+C)
   ```bat
   kubectl -n lorelab get pods -o wide
   kubectl -n lorelab get svc
   kubectl -n lorelab get deploy,pvc
   ```
3. Open **http://localhost:30080**. For the local-IP link run `ipconfig`, take the *IPv4 Address* (e.g. 192.168.1.5) and open **http://192.168.1.5:30080** (from another device on the same Wi-Fi, allow port 30080 in Windows Firewall if asked).
4. Proof of the connections:
   ```bat
   curl http://localhost:30080/api/health
   kubectl -n lorelab logs deploy/backend --tail=20
   kubectl -n lorelab exec deploy/database -- psql -U lorelab -d lorelab -c "SELECT id, name FROM world;"
   ```
   The health answer `"database":"connected"` comes from the browser → frontend → backend → database path; the `psql` output shows the worlds you created in the browser.
   *If localhost:30080 does not open:* `kubectl -n lorelab port-forward --address 0.0.0.0 svc/frontend 30080:80`
5. Remove later: `kubectl delete namespace lorelab`

## Section D: Selenium (screenshot: test run)
```bat
python -m pip install selenium
cd selenium
set LORELAB_URL=http://localhost:30080
python test_lorelab_selenium.py
```
Expected: `Ran 6 tests ... OK`. Screenshots of every test are saved in `selenium\screenshots\`.
`set HEADLESS=0` before running to watch Chrome do it.

| # | Test | Checks |
|---|---|---|
| 1 | Home page loads | title, hero text, form visible |
| 2 | Frontend → backend → database | status line says *DATABASE CONNECTED*; `/api/health` answer |
| 3 | Form validation | empty form → error message, nothing created |
| 4 | Create world | saved and its detail page opens |
| 5 | Add character | card appears, counter = 1 |
| 6 | Navigation | new world in the atlas, its card opens it, back link works |

## Run the automated tests yourself (optional)
```bat
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -v tests
cd ..\frontend
npm run build
npm test
```

---

## Viva notes (short answers)
- **3-tier:** presentation (nginx frontend), logic (Flask API), data (PostgreSQL). Each tier is its own image and container, so each can be changed and scaled alone.
- **Why nginx proxies `/api/`:** the browser only knows one address (the frontend); nginx forwards API calls to the backend by its service name `backend`, so the backend and database are never exposed.
- **Dockerfile vs image vs container:** recipe → built package → running copy.
- **Multi-stage frontend Dockerfile:** stage 1 (Node) checks and builds the site, stage 2 (nginx) only serves it, so the final image is small.
- **Docker Compose:** one file starts all services; `depends_on` + health checks make them start in order (database → backend → frontend).
- **Network `lorelab-net`:** containers find each other by name (`database`, `backend`) through Docker's DNS.
- **Volume `lorelab_db_data`:** PostgreSQL data lives outside the container, so it survives `docker compose down`. `down -v` would delete it.
- **CI/CD:** CI = build and test every change automatically; CD = deliver/deploy it automatically. Ours: build → tests → push images → deploy to Kubernetes → Selenium.
- **Why tag images with the commit SHA:** every deployment points to the exact code version; `latest` alone cannot be traced back.
- **Secrets:** Docker Hub token in GitHub Secrets, DB password in a Kubernetes Secret, never in code.
- **Kubernetes objects:** *Pod* = running container(s); *Deployment* = keeps N pods running and replaces failed ones; *Service* = stable name + load balancing to pods (ClusterIP = inside only, NodePort = opened on the PC); *PVC* = disk for the database; *Namespace* = a folder for our app's objects; *Secret* = password store.
- **Probes:** readiness = send traffic only when ready (backend is ready only when it can query the DB); liveness = restart it if it hangs.
- **Why the database has 1 replica:** two PostgreSQL servers must not write to the same disk; backend and frontend run 2 copies each.
- **kind (in the pipeline):** "Kubernetes in Docker", a real cluster inside the GitHub runner, used to test the deployment on every push.
- **Selenium:** drives a real Chrome like a user; it tests what the user sees, end to end through all three tiers.
