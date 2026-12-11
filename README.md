# Resume Tailoring Desk

An AI app that tailors a Word resume to a specific job description. You upload your resume (.docx) and paste the job description. The AI rewrites bullets to match the role without inventing experience. The app then checks the layout against the real page size and keeps the resume to a full page. Every version is saved in an application tracker and an archive.

ENG4577 / IEOR4577 AI Tools & Applications, Fall 2026: team project.

## Live Deployment

**Live Demo:** [Resume Tailoring Desk](https://resume-desk-ls5g5s73hq-uc.a.run.app)

- **Hosting:** Google Cloud Run
- **Infrastructure:** Terraform
- **Container Build:** Google Cloud Build
- **Container Registry:** Google Artifact Registry
- **AI Provider:** OpenAI
- **Secret Management:** Google Secret Manager
- **Deployment Status:** Successfully deployed and publicly accessible.
- **Testing Status:** End-to-end UAT completed. Resume tailoring, Word document download, application tracking, and resume archiving are all functional.

The application is available for live demonstration and course evaluation.

## Architecture

```mermaid
flowchart LR
  U[Browser<br/>frontend/index.html + runtime.js] -- "POST /api/generate (NDJSON stream)" --> R
  subgraph GCP [Google Cloud project]
    R[Cloud Run service<br/>FastAPI container, scale 0 to 2] -- reads key --> S[(Secret Manager<br/>LLM API key)]
    A[(Artifact Registry<br/>Docker images)] -- image --> R
  end
  R -- "Chat Completions (streaming)" --> L[OpenAI GPT-5.5<br/>or Claude]
  T[Terraform] -. creates .-> GCP
```

| Layer | What it does | Where |
|---|---|---|
| Frontend | Reads the .docx in the browser, builds the prompt, measures the layout at real page size, writes the tailored .docx, stores the tracker in localStorage | `frontend/index.html` |
| Runtime bridge | Connects the page to our backend: streams answers, handles cancel, access code and downloads | `frontend/runtime.js` |
| Backend | FastAPI: `/healthz`, `/api/generate` (streams the model's answer), serves the frontend; rate limit, size limit, optional access code, structured logs | `backend/app/` |
| LLM | OpenAI (the course key) by default: Fast uses `gpt-5.4-mini`, Balanced and Most capable use `gpt-5.5`, in JSON mode (we tested `gpt-4o`: it invented experience to fill the page, `gpt-5.5` did not). Claude Opus 5.5 is also supported (`LLM_PROVIDER=anthropic`), where the setting maps to effort low / medium / high | `backend/app/llm_openai.py`, `llm.py` |
| Container | One small CPU image (python:3.12-slim), non-root user, health check | `Dockerfile` |
| Infrastructure as code | Artifact Registry, Secret Manager, service account with least privilege, Cloud Run with probes and scale-to-zero | `terraform/` |
| CI | Unit tests + `terraform validate` on every push | `.gitlab-ci.yml` |

### How the AI works

The model gets the candidate's resume, the job description and a "skill" file: a set of tailoring rules. The built-in skill is truthful tailoring: it reframes real experience and never invents anything. The model replies with paragraph-level edits as JSON, not a whole new resume, so the original Word formatting is kept. The page then runs a check-and-fix loop:

1. Apply the edits to the original .docx and lay it out at real page size.
2. Measure: page count, short last lines, structure rules (for example at least 2 work entries, no empty sections, skills in at most 4 lines).
3. If the resume is short of a page or breaks a rule, send the model a small fix-only request, or restore the most relevant removed experience.
4. Repeat up to 3 times, then save the version to the tracker.

## Run locally

Needs Python 3.12 (or Docker) and an API key.

```bash
# with Docker
cp .env.example .env            # then set OPENAI_API_KEY
docker build -t resume-desk .
docker run --rm -p 8080:8080 --env-file .env resume-desk
# open http://localhost:8080
```

```bash
# without Docker
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export LLM_PROVIDER=openai OPENAI_API_KEY=...       # Windows PowerShell: $env:OPENAI_API_KEY="..."
uvicorn app.main:app --reload --port 8080
python -m pytest -q                                 # tests use a fake model, no key needed
```

## Deploy to Google Cloud

Needs `gcloud`, `docker` and `terraform` on your laptop, and a GCP project with billing (course credits).

```bash
gcloud auth login
gcloud auth application-default login      # Terraform uses these credentials
cp terraform/terraform.tfvars.example terraform/terraform.tfvars   # set project_id
scripts/deploy.sh v1
```

`scripts/deploy.sh` runs four steps and asks you to confirm each Terraform change:

1. **Create the base resources.** Terraform creates the Artifact Registry repository, the Secret Manager secret and the Cloud Run service account.
2. **Store the API key.** If the secret is empty, the script asks you to paste the API key once. The key goes straight to Secret Manager. It is never written to a file or kept in Terraform state.
3. **Build and push the image.** The image is built for `linux/amd64`, which matters on Apple Silicon Macs, and pushed to Artifact Registry.
4. **Deploy and check.** Terraform deploys the image to Cloud Run. The script prints the public URL and checks `/healthz`.

Redeploy after a code change: `scripts/deploy.sh v2`. Logs: Cloud Run → resume-desk → Logs. Each request logs one JSON line with the tier, the sizes, the outcome and the duration. Resume text is never logged.

**Clean up after grading:** `cd terraform && terraform destroy`. With scale-to-zero the service costs nothing while idle. The registry, the secret and the model API calls are the only ongoing costs.

### Final Deployment Notes

The final deployment was completed using Google Cloud Shell, Google Cloud Build, and Terraform. Cloud Build was used to build and push the container image to Artifact Registry.

The homepage, configuration API, and all core application features were successfully tested on the deployed Cloud Run service.

Known limitation: the public `/healthz` endpoint currently returns HTTP 404, but this does not affect the tested application features.

### Optional settings

| Variable | Default | Purpose |
|---|---|---|
| `llm_provider` | `openai` | `anthropic` uses Claude instead (put that key in the same secret) |
| `openai_model` / `openai_model_quick` | `gpt-5.5` / `gpt-5.4-mini` | Change if the course key allows other models |
| `access_code` | empty | Visitors must enter this code before the AI works, so strangers with the URL can't spend the API credits |
| `max_instances` | 2 | Upper bound on Cloud Run instances |
| `public` | true | Grants `allUsers` the invoker role. If your organization blocks public access, set `false` and open the app with `gcloud run services proxy resume-desk --region us-central1` |

### Full Presentation Recording

https://drive.google.com/file/d/1WymLCrJc_n14XxKme7wImR2IXlnOu3yx/view?usp=drive_link

## What changed from the original prototype

The first version ran as a page on claude.ai and used that platform's storage, Claude access and job-board connectors. To deploy it ourselves:

- **AI calls.** They now go to our own backend, through `frontend/runtime.js`, which keeps the same interface so the page code is almost unchanged.
- **Storage.** The tracker and archive are saved in the browser (localStorage).
- **Job search.** The "Find jobs" tab (Indeed / ZipRecruiter / Dice connectors) is hidden, because those connectors only exist inside Claude.

## Team

See [docs/TEAM.md](docs/TEAM.md) for who owns what.
