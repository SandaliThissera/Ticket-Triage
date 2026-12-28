# Technical decision note

**Architecture.** A TF-IDF and logistic regression classifier is cheap, fast and enough for four teams. A SageMaker pipeline trains, evaluates and registers it from immutable container images. Deployment is a separate GitHub Actions workflow using short-lived OIDC credentials, and inference requires IAM-signed requests.

**Registration and release.** A version is registered only if held-out macro F1 is at least 0.85 and every team's recall is at least 0.75. The per-team floor stops a good average hiding a team that is routinely misrouted. Registered versions await manual approval, and only approved packages can be deployed. The data is synthetic and templated, so these scores say little about performance on real tickets.

**Foundation model safety.** PII is masked by pattern matching before any request, and a Bedrock guardrail anonymises or blocks what remains on input. The ticket is treated as untrusted data. Output must be JSON with fixed fields, lengths and priority values, and is rejected if it holds PII, links or listed dangerous instructions; the guardrail then checks it again. Rejected output is never shown. Pattern matching can miss unusual formats, so the analyst still reviews every note. The global inference profile may process data outside the chosen region, which would need review before real use.

**Failure handling.** Calls have connect and read timeouts and limited retries. If the foundation model fails, the predicted team is kept and a fixed manual-review note is returned. If the classifier fails or scores below 0.40, the ticket is marked Unassigned.

**Rollback.** Run the deployment workflow with the previous approved package ARN. It updates the endpoint through CloudFormation and checks that the response carries that release's `modelVersion`. Then confirm the endpoint is InService and that error and latency metrics are normal.
