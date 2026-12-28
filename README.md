# IT ticket triage on AWS

A custom model predicts the responsible team (access, application, hardware, network). A Bedrock model drafts a summary and handover note for the analyst.

## Architecture

```mermaid
flowchart LR
  L[scripts/deploy.sh] --> P
  subgraph P[SageMaker pipeline]
    T[Train] --> E[Evaluate] --> G{Release criteria}
    G -->|pass| R[Registry: pending approval]
    G -->|fail| F[Execution fails]
  end
  R -->|manual approval| D[GitHub Actions deploy, OIDC]
  D --> EP[SageMaker endpoint]
  U[Analyst CLI] --> M[Mask PII] -->|IAM signed| EP
  M --> GI[Guardrail: input] --> FM[Bedrock Claude Haiku 4.5] --> V[Schema and safety checks] --> GO[Guardrail: output] --> U
  FM -. error or rejection .-> FB[Fallback: manual review] --> U
```

## Setup

Run in AWS CloudShell (or any shell with AWS CLI v2 and Docker Buildx). Set a budget alert first. This project ran in `ap-south-1`, the only region the AWS free-plan account allowed for these services.

```bash
pip install uv   # or: curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.13 /tmp/venv && source /tmp/venv/bin/activate
uv pip install -r requirements-dev.txt
export AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1 AWS_PROFILE=default WORKSHOP_STACK=ticket-triage
aws configure set region $AWS_REGION --profile default
export WORKSHOP_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
# The account had no quota for the default CPU training instance.
export WORKSHOP_TRAINING_INSTANCE_TYPE=ml.g5.xlarge WORKSHOP_INSTANCE_TYPE=ml.c5.large
command -v shasum || sudo dnf install -y perl-Digest-SHA
```

## Run

1. **Local tests**, including the failing model: `pytest -v -s`
2. **Build, evaluate and register:** `bash scripts/deploy.sh v2` (use a new label for every run)
3. **GitHub access (once):** push to `main`, then
   ```bash
   subject=$(curl -s https://api.github.com/repos/OWNER/REPO | python3 -c 'import json,sys; d=json.load(sys.stdin); print("repo:%s@%s/%s@%s:ref:refs/heads/main" % (d["owner"]["login"], d["owner"]["id"], d["name"], d["id"]))')
   bash scripts/setup-github-iam.sh "$subject"
   ```
   Add the outputs as repository variables ([table](docs/model-registry-ci-cd.md#set-github-repository-variables)), including `WORKSHOP_STACK=ticket-triage`.
4. **Approve** the version in SageMaker Studio (model group `ticket-triage-registry`).
5. **Deploy:** Actions > *Deploy approved SageMaker release*, paste the model package ARN, leave `rollback_demo` unchecked.
6. **Authentication check:** `python scripts/check_auth.py`
7. **Guardrail:** `python infra/create_guardrail.py`, then run the two printed `export` lines.
8. **Application:** `python app/triage.py "VPN keeps disconnecting. Regards, Kamal Perera (kamal.perera@example.com)"`
9. **Failure demo:** `FM_MODEL_ID=does-not-exist python app/triage.py "VPN keeps disconnecting"`
10. **Clean up:** follow [docs/costing.md](docs/costing.md), and delete the guardrail. The endpoint bills by the hour until deleted.

**Rollback:** run the deploy workflow with the previous approved package ARN and `rollback_demo` unchecked. It checks that the endpoint returns that release's `modelVersion`.

## Reused code and contributions

Built on [rav94/sagemaker-ai-signal-to-action-workshop](https://github.com/rav94/sagemaker-ai-signal-to-action-workshop) (MIT, see `LICENSE`): containers, training, serving, pipeline, CloudFormation and deployment workflow. Files under `docs/` are the workshop's and describe its complaint example. Names such as `complaints.csv` are kept from it.

Changes for this assessment: IT ticket data and labels; release criteria (macro F1 and worst-team recall) with a failing-model test; the `app/` Bedrock integration with PII masking, output validation, guardrail and fallback; authentication check. Changes were drafted with AI assistance (Claude).

My work: set up and ran the AWS pipeline, registry approval and GitHub deployment; adapted the run to my account's region and instance quotas; ran and recorded the authentication, safety and failure tests.

`data/complaints.csv` is synthetic (`data/generate_data.py`); all personal details are fabricated.

## Evidence

| Criterion | Link |
|---|---|
| Local tests, including the failing-model gate | [01](evidence/01-tests.png) |
| Cloud pipeline and release gate | [02](evidence/02-pipeline.png) |
| Model registry and approval | [03](evidence/03-approval.png) |
| Separate deployment workflow | [04](evidence/04-deployment.png) |
| Authentication, masking, model call and fallback | [05](evidence/05-app.png) |
| Guardrail and output rejection | [06](evidence/06-guardrail.png) |
| Rollback strategy | [Decision note](DECISION_NOTE.md) |