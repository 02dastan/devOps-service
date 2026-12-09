# devOps-service

## What it does
This is a small HTTP service I built with FastAPI for my INF 345 DevOps course. It has four endpoints: `GET /` returns a greeting, `GET /healthz` returns `{"status": "ok"}` and is the health check I will use later for Docker and Kubernetes, `GET /notes` returns a hard-coded list of notes, and `GET /time` returns the current UTC time. It has no database. I keep it small on purpose, because the course is about the path from my laptop to production, not about the app itself.

## How to run
I start the service with one command:

```bash
./scripts/run.sh
```

The script creates a virtual environment in `.venv`, installs the packages from `requirements.txt`, and starts uvicorn. Then I open `http://localhost:8080/`.

## How to test
I run the tests with:

```bash
./scripts/test.sh
```

It installs the dependencies, runs pytest (6 tests that call the real app), and prints `TESTS: n/n`. It exits with code 0 if everything passes and a non-zero code if something fails.

## Greeting
`GET /` returns the text from the `GREETING` environment variable. If it is not set, the answer is `Hello, DevOps`. For example, `GREETING="Hi there" ./scripts/run.sh` changes it.

## Port
The service reads the port from the `PORT` environment variable and uses 8080 if it is not set. For example, `PORT=9000 ./scripts/run.sh` starts it on port 9000.

## How to deploy
My app runs on Kubernetes, and Argo CD deploys it from Git: it follows the `main` branch and applies the `k8s/` folder (`argocd/application.yaml`). I never run `kubectl apply` for a release.

One-time setup on a cluster (kind or minikube) with Argo CD installed:

    kubectl create secret generic app-secret --from-literal=API_KEY=<a-random-value>
    kubectl apply -n argocd -f argocd/application.yaml

The secret is created on the cluster only, never in Git.

Every release:

1. I merge a pull request into `main`. CI runs the tests, builds the image and pushes it to GHCR as `ghcr.io/02dastan/devops-service:<full commit SHA>`. If a test fails, no image is published.
2. In a new pull request I put that SHA into `image:` in `k8s/deployment.yaml`, and merge it.
3. Argo CD sees the new commit on `main` and syncs the cluster within three minutes: a rolling update to the new Pods.

I check it with `kubectl get pods` and `kubectl rollout status deployment/devops-service`, and in Grafana on the dashboard from `dashboards/devops-service.json`.

## Rollback

Argo CD deploys what is on the `main` branch, from the `k8s` folder.
To roll back, undo the commit that deployed the bad version, with a new commit:

    git log --oneline -- k8s/deployment.yaml
    git revert <commit>          # for a merged pull request: git revert -m 1 <merge commit>
    git push

Argo CD deploys the previous version within three minutes. Do not use
`kubectl rollout undo`: self-heal would put the bad version back.
