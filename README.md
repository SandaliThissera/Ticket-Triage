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

Needs AWS CLI v2, Docker with Buildx, Python 3.13 and a GitHub repository. Set a budget alert first.

```bash
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export AWS_PROFILE=your-profile AWS_REGION=us-east-1 WORKSHOP_STACK=ticket-triage
export WORKSHOP_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

## Run

1. **Local tests**, including the failing model: `pytest -v -s`
2. **Build, evaluate and register:** `bash scripts/deploy.sh v1`
3. **GitHub access (once):** push to `main`, then
   ```bash
   subject=$(gh api repos/OWNER/REPO --jq '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"')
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

**Add here:** what you changed or wrote yourself.

`data/complaints.csv` is synthetic (`data/generate_data.py`); all personal details are fabricated.

## Evidence

| Criterion | Link |
|---|---|
| Pipeline run and release gate | TODO |
| Registry versions and approval | TODO |
| Deployment run and authentication check | TODO |
| Foundation model, guardrail and fallback | TODO |
| Demo video (max 5 minutes) | TODO |
