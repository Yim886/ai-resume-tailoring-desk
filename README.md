# AI Resume Tailoring Desk

**An AI-powered resume tailoring application combining human-in-the-loop workflows, data-driven product iteration, and cloud infrastructure.**

Resume Tailoring Desk helps job seekers customize Word resumes for specific job descriptions while preserving original formatting and emphasizing truthful representation of professional experience.

Developed as a collaborative team project for ENG4577 / IEOR4577 AI Tools & Applications at Columbia University, Fall 2026.

![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![OpenAI](https://img.shields.io/badge/AI-OpenAI-412991)
![Google Cloud](https://img.shields.io/badge/Google_Cloud-Cloud_Run-4285F4)
![Terraform](https://img.shields.io/badge/Infrastructure-Terraform-844FBA)
![Docker](https://img.shields.io/badge/Container-Docker-2496ED)

## Project Highlights

| Metric | Result |
|---|---:|
| User acceptance testing rounds | 2 |
| Round 1 participants | 8 |
| Round 2 participants | 20 |
| Preferred Resume Tailoring Desk over ChatGPT | **75%** |
| Reported easy setup | **85%** |
| Reported acceptable waiting time | **80%** |
| Reported little formatting work | **75%** |
| Recovered omitted experiences through follow-up refinement | **12/16 users** |

The percentages above are based on the second round of UAT. These results represent preliminary evidence from a small user study rather than population-level performance estimates.

## Live Demo & Project Materials

- [Live Application](https://resume-desk-ls5g5s73hq-uc.a.run.app)
- [Product Demo Video](https://drive.google.com/file/d/17Ht6gD8wHdH8xaqlndgNSztbr3AOjco7/view?usp=sharing)
- [Full Presentation Recording](https://drive.google.com/file/d/1WymLCrJc_n14XxKme7wImR2IXlnOu3yx/view?usp=sharing)
- [Final Presentation Slides](deliverables/4577_004_Resume_Tailoring_Desk_Final_Slides.pptx)
- [Team Contributions](docs/TEAM.md)

**Note:** The live application may take 30–60 seconds to load on the first visit. Please use sample or anonymized resumes when exploring the public demonstration.

## 1. Problem Statement

Job seekers frequently use general-purpose AI tools to tailor resumes for individual job descriptions. However, these workflows often involve several challenges:

- Repeated prompting and manual revisions.
- Loss of original Word document formatting.
- Omission of relevant professional experiences.
- Risk of AI-generated unsupported claims.
- Difficulty managing multiple resume versions across applications.

Our objective was to develop a dedicated AI application that makes resume tailoring more structured, controllable, and efficient.

## 2. Product Solution

Resume Tailoring Desk provides an end-to-end workflow for resume customization.

| Feature | Description |
|---|---|
| AI Resume Tailoring | Rewrites existing resume bullets based on a target job description. |
| Truthful Tailoring | Uses structured instructions designed to prevent invented experience. |
| Word Formatting Preservation | Applies paragraph-level edits to the original `.docx` file. |
| Layout Validation | Measures the resume against real page dimensions. |
| Automated Check-and-Fix | Iteratively addresses layout and content issues. |
| Human-in-the-Loop Refinement | Allows users to review and refine generated content. |
| Application Tracker | Organizes tailored resumes and job applications. |
| Resume Archive | Saves and manages previous resume versions. |

### Product Workflow

```mermaid
flowchart TD
    A[Upload Word Resume] --> C[AI Resume Tailoring]
    B[Provide Job Description] --> C
    C --> D[Generate Structured Edits]
    D --> E[Apply Edits to Word Document]
    E --> F[Validate Layout and Content]
    F --> G{Requirements Met?}
    G -- No --> H[Targeted AI Refinement]
    H --> E
    G -- Yes --> I[User Review]
    I --> J[Download Tailored Resume]
    I --> K[Application Tracker and Archive]
```

## 3. User Research & Product Analytics

We conducted two rounds of user acceptance testing to identify usability issues, prioritize improvements, and evaluate the revised product.

### Round 1 — Identify User Pain Points

**Sample size: 8 participants**

| Identified Issue | Participants | Percentage |
|---|---:|---:|
| Unacceptable waiting time | 6/8 | 75% |
| Formatting issues | 5/8 | 62.5% |
| Omitted relevant experience | 5/8 | 62.5% |
| Required setup assistance | 4/8 | 50% |

The findings informed product improvement priorities across response time, onboarding, formatting preservation, and content completeness.

### Round 2 — Comparative Product Evaluation

**Sample size: 20 participants**

Participants evaluated Resume Tailoring Desk and ChatGPT using the same resume and job description inputs. Testing order was varied to reduce potential order effects.

| Product Preference | Participants | Percentage |
|---|---:|---:|
| Resume Tailoring Desk | 15 | **75%** |
| ChatGPT | 3 | 15% |
| No preference | 2 | 10% |

Additional usability results:

| Evaluation Metric | Result |
|---|---:|
| Easy setup | 17/20 |
| Acceptable waiting time | 16/20 |
| Little formatting work | 15/20 |
| Recovery of omitted experience among follow-up users | 12/16 |

### From User Feedback to Product Decisions

| User Pain Point | Product Improvement Priority |
|---|---|
| Long waiting time | Improve generation efficiency and offer model capability options. |
| Setup difficulties | Simplify the onboarding and resume tailoring workflow. |
| Formatting issues | Preserve Word formatting and validate actual page layout. |
| Missing experience | Support targeted refinement and recovery of relevant content. |

The evaluation provides preliminary evidence of product usability and user preference. Different sample sizes and testing conditions across the two rounds limit direct causal comparisons.

## 4. My Contributions — Yimeng Qin

My responsibilities focused on user research, product analytics, data-driven product iteration, cloud deployment, and production validation.

### User Research & Product Analytics

- Designed and conducted two rounds of user acceptance testing.
- Defined evaluation criteria covering usability, waiting time, formatting, and content completeness.
- Analyzed comparative product preferences and user feedback.
- Translated qualitative and quantitative findings into product improvement priorities.

### Product Iteration

- Identified onboarding friction and workflow usability issues.
- Collaborated with the development team to prioritize product improvements.
- Evaluated the revised product through follow-up comparative testing.

### Cloud Deployment & Production Validation

- Completed the final application deployment using Google Cloud Shell, Cloud Build, Artifact Registry, Terraform, and Cloud Run.
- Troubleshot infrastructure and deployment issues.
- Validated the deployed application and its core end-to-end workflows.

### Project Delivery

- Contributed to final presentation materials and project documentation.
- Edited the final presentation recording.
- Organized project deliverables for submission and demonstration.

## 5. Technical Architecture

```mermaid
flowchart LR
    U["Browser<br/>frontend/index.html + runtime.js"] -- "POST /api/generate (NDJSON stream)" --> R
    subgraph GCP [Google Cloud Project]
        R["Cloud Run<br/>FastAPI Container"] -- Reads key --> S[("Secret Manager<br/>LLM API Key")]
        A[("Artifact Registry<br/>Docker Images")] -- Container image --> R
    end
    R -- "Chat Completions (Streaming)" --> L["OpenAI GPT-5.5<br/>or Claude"]
    T[Terraform] -. Creates .-> GCP
```

| Layer | Implementation | Location |
|---|---|---|
| Frontend | Browser-based Word processing, prompt construction, page layout measurement, document generation, and localStorage | `frontend/index.html` |
| Runtime Bridge | Streaming responses, cancellation, access code handling, and downloads | `frontend/runtime.js` |
| Backend | FastAPI endpoints, request streaming, rate limits, size limits, optional access code, and structured logging | `backend/app/` |
| LLM | OpenAI by default, with optional Anthropic support | `backend/app/llm_openai.py`, `backend/app/llm.py` |
| Container | Python 3.12 slim image, non-root user, and health check | `Dockerfile` |
| Infrastructure | Artifact Registry, Secret Manager, service account, and Cloud Run | `terraform/` |
| CI | Unit tests and Terraform validation on every push in the original GitLab repository | `.gitlab-ci.yml` |

### Model Configuration

The application supports multiple capability settings.

| Setting | Default OpenAI Model |
|---|---|
| Fast | `gpt-5.4-mini` |
| Balanced | `gpt-5.5` |
| Most Capable | `gpt-5.5` |

Anthropic support is available through `LLM_PROVIDER=anthropic`, with the capability settings mapped to low, medium, and high effort.

During prototype testing, GPT-4o sometimes generated unsupported experience to fill the page. GPT-5.5 did not exhibit this behavior in the team's observed tests. These observations are not a guarantee against future hallucinations.

## 6. AI Check-and-Fix Mechanism

Rather than generating an entirely new resume, the model receives:

- The candidate's existing resume.
- The target job description.
- A skill file containing truthful tailoring rules.

The model returns paragraph-level edits in JSON format, allowing the application to preserve the original Word document structure.

The application then executes a validation and refinement loop:

1. Apply structured edits to the original `.docx`.
2. Measure the document at real page size.
3. Evaluate page count, short final lines, and structural requirements.
4. Send a targeted fix-only request when a requirement is not met, or restore relevant removed experience.
5. Repeat up to three times.
6. Save the resulting version to the application tracker.

Example structural requirements include maintaining at least two work experience entries, avoiding empty sections, and limiting the skills section to four lines.

This approach combines LLM generation with deterministic document validation and user oversight.

## 7. Cloud Deployment & DevOps

| Component | Technology |
|---|---|
| Hosting | Google Cloud Run |
| Infrastructure as Code | Terraform |
| Container Build | Google Cloud Build |
| Container Registry | Google Artifact Registry |
| AI Provider | OpenAI |
| Secret Management | Google Secret Manager |
| Containerization | Docker |
| Original CI Pipeline | GitLab CI |

The final application was deployed using Google Cloud Shell, Google Cloud Build, and Terraform.

Cloud Build builds and pushes the container image to Artifact Registry. Terraform provisions the infrastructure and deploys the container to Cloud Run.

### Production Validation

The deployed application was tested for:

- Homepage availability.
- Configuration API accessibility.
- AI-powered resume tailoring.
- Word document generation and download.
- Application tracking.
- Resume archiving.

The original GitLab CI pipeline passed its final validation.

### Known Limitations

- The first visit may experience a longer loading time.
- The public `/healthz` endpoint returned HTTP 404 during final deployment validation, although the tested core application features remained functional.
- The application tracker and archive use browser localStorage rather than a centralized database.
- AI-generated content requires user review.
- Job-board connectors from the original Claude-based prototype are not available in the standalone deployment.

## 8. Repository Structure

| Directory / File | Description |
|---|---|
| `backend/` | Backend implementation and LLM integration |
| `frontend/` | Frontend application and document processing |
| `terraform/` | Google Cloud infrastructure configuration |
| `scripts/` | Deployment and supporting scripts |
| `docs/` | Project documentation and team contributions |
| `deliverables/` | Final presentation slides and product demo video |
| `Dockerfile` | Application container configuration |
| `.env.example` | Example environment configuration |
| `.gitignore` | Git exclusion rules |
| `.gitlab-ci.yml` | Original GitLab CI configuration |

## 9. Run Locally

Requires Python 3.12 or Docker, and a supported LLM API key.

### Option A: Docker

```bash
cp .env.example .env
# Set OPENAI_API_KEY in .env

docker build -t resume-desk .
docker run --rm -p 8080:8080 --env-file .env resume-desk
```

Open `http://localhost:8080`.

### Option B: Python

```bash
cd backend

python -m venv .venv
source .venv/bin/activate

pip install -r requirements-dev.txt

export LLM_PROVIDER=openai
export OPENAI_API_KEY=...

uvicorn app.main:app --reload --port 8080
```

For Windows, activate the virtual environment with `.venv\Scripts\activate` and configure environment variables using the appropriate shell syntax.

### Run Tests

```bash
cd backend
python -m pytest -q
```

Tests use a fake model and do not require an API key.

## 10. Deploy to Google Cloud

Requires `gcloud`, Docker, Terraform, and a Google Cloud project with billing enabled.

```bash
gcloud auth login
gcloud auth application-default login

cp terraform/terraform.tfvars.example terraform/terraform.tfvars

# Configure project_id in terraform.tfvars

scripts/deploy.sh v1
```

The deployment script performs four main steps:

1. **Provision infrastructure:** Create Artifact Registry, Secret Manager, and the Cloud Run service account.
2. **Configure secrets:** Store the API key in Secret Manager rather than a local file or Terraform state.
3. **Build and push the image:** Build the container for `linux/amd64` and push it to Artifact Registry.
4. **Deploy and validate:** Deploy the Cloud Run service and attempt to validate the health endpoint.

### Redeployment

```bash
scripts/deploy.sh v2
```

### Monitoring

Application logs are available through Google Cloud Run.

Structured request logs include the selected model tier, request sizes, outcomes, and request duration. The application is designed not to log resume text.

### Optional Infrastructure Settings

| Variable | Default | Purpose |
|---|---|---|
| `llm_provider` | `openai` | Select OpenAI or Anthropic. |
| `openai_model` | `gpt-5.5` | Configure the primary OpenAI model. |
| `openai_model_quick` | `gpt-5.4-mini` | Configure the fast model. |
| `access_code` | Empty | Optionally restrict access to AI generation. |
| `max_instances` | 2 | Limit the number of Cloud Run instances. |
| `public` | `true` | Control public invocation access. |

If public access is restricted by organizational policy, use:

```bash
gcloud run services proxy resume-desk --region us-central1
```

### Resource Cleanup

For independently deployed environments, resources can be removed when no longer needed:

```bash
cd terraform
terraform destroy
```

Only run this command after confirming the selected project and Terraform state. It removes managed infrastructure.

Cloud Run supports scale-to-zero, while other cloud resources and model API usage may incur charges.

## 11. Evolution from the Original Prototype

The initial prototype ran inside Claude and relied on its integrated storage, AI access, and job-board connectors.

To support independent deployment, the team introduced several changes:

| Component | Standalone Implementation |
|---|---|
| AI Calls | Dedicated backend connected through `frontend/runtime.js`. |
| Storage | Browser localStorage for the tracker and resume archive. |
| Job Search | Hidden because the original connectors are unavailable outside Claude. |
| Infrastructure | Containerized application deployed through Google Cloud and Terraform. |

## 12. Team & Acknowledgments

This project was developed collaboratively at Columbia University.

| Team Member | Primary Contributions |
|---|---|
| Linjie (Brian) | Full-stack development, AI integration, and product demo |
| Xuqi (Yuky) | Benchmark research, backend testing, DevOps validation, and presentation materials |
| Yimeng Qin | User research, UAT, product analytics, product iteration, cloud deployment, production validation, and final project delivery |

See [docs/TEAM.md](docs/TEAM.md) for detailed team responsibilities.

This GitHub repository is a portfolio copy of the original collaborative course project. The original GitLab development history and team contributions are preserved.

---

**Project Areas:** Generative AI · AI Product Management · Product Analytics · User Research · Human-in-the-Loop AI · Cloud Deployment · Infrastructure as Code · DevOps
