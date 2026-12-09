# Team plan

Presentation: **Thursday Dec 10** (final class). Submit code, slides and the demo video to the course GitLab repo the night before.

## Who owns what

| | Owner | Owns | Presents |
|---|---|---|---|
| A | _name_ | App and AI logic: `frontend/`, prompts, the check-and-fix layout loop; end-to-end testing with real resumes; records the demo video | Functionality, how the AI works, demo |
| B | Xuqi Yan | Backend and container: `backend/`, `Dockerfile`, tests; API-key handling, rate limit, access code, logging | Architecture, backend design, security |
| C | Xuqi Yan | Infrastructure and repo: `terraform/`, `scripts/deploy.sh`, `.gitlab-ci.yml`, GCP project, README; collects the slides | DevOps: Docker → Artifact Registry → Terraform → Cloud Run, cost control |

## Interface between frontend and backend

`POST /api/generate` with body `{ "prompt": string, "model_tier": "quick" | "default" | "complex" }`.
Optional header `X-Access-Code` when the deployment sets `ACCESS_CODE`.

The response streams one JSON object per line (`application/x-ndjson`):

```
{"type": "delta", "text": "..."}                         // repeated
{"type": "done", "truncated": false, "model": "..."}     // last line on success
{"type": "error", "code": "rate_limited", "message": "..."}  // last line on failure
```

Errors before streaming starts come back as HTTP 401 / 413 / 422 / 429 / 500 with `{"code", "message"}`.

## Checklists

**A: app**
- [ ] Run locally (README → Run locally) and tailor your own resume end to end
- [ ] Check the downloaded .docx in Word: one full page, formatting kept
- [ ] Try all three speed settings; note the time each takes for the slides
- [ ] Record the demo (under 2 minutes): upload resume → paste job description → tailored resume → download → tracker

**B: backend**
- [ ] `cd backend && python -m pytest -q` passes
- [ ] `docker build` and `docker run` work on your laptop; `curl localhost:8080/healthz`
- [ ] Be ready to explain: why the key stays on the server, NDJSON streaming, rate limit and access code

**C: infrastructure**
- [ ] GCP project with credits; `gcloud auth login` and `gcloud auth application-default login`
- [ ] `scripts/deploy.sh v1` → public URL works; share it with A for testing
- [ ] Create the GitLab repo, push, and check that CI passes
- [ ] Slides (8 max): team & contributions, problem, features, architecture diagram, AI loop, DevOps, demo, lessons
- [ ] After grading: `terraform destroy`

## Timeline

| When | What |
|---|---|
| Tue Dec 8 evening | Agree on this plan; C sets up GCP + GitLab; A and B run the app locally |
| Wed Dec 9 day | C deploys; A tests on the live URL with real resumes; B fixes any backend issues |
| Wed Dec 9 evening | Demo video recorded, slides done, everything pushed; freeze |
| Thu Dec 10 | Present; keep the service up until TAs have graded, then destroy |
