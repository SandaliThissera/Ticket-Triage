"""Create the Bedrock guardrail and print the variables the app needs. Run once."""
import boto3

bedrock = boto3.client("bedrock")
filters = [{"type": t, "inputStrength": "HIGH", "outputStrength": "HIGH"}
           for t in ("HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT")]
filters.append({"type": "PROMPT_ATTACK", "inputStrength": "HIGH", "outputStrength": "NONE"})
pii = [{"type": t, "action": "ANONYMIZE"} for t in ("NAME", "EMAIL", "PHONE", "ADDRESS", "IP_ADDRESS")]
pii += [{"type": t, "action": "BLOCK"} for t in ("PASSWORD", "AWS_ACCESS_KEY", "AWS_SECRET_KEY",
                                                  "CREDIT_DEBIT_CARD_NUMBER")]

guardrail = bedrock.create_guardrail(
    name="ticket-triage", description="Ticket triage safety controls",
    contentPolicyConfig={"filtersConfig": filters},
    sensitiveInformationPolicyConfig={"piiEntitiesConfig": pii},
    blockedInputMessaging="Input blocked.", blockedOutputsMessaging="Output blocked.")
version = bedrock.create_guardrail_version(guardrailIdentifier=guardrail["guardrailId"])["version"]
print(f"export GUARDRAIL_ID={guardrail['guardrailId']}\nexport GUARDRAIL_VERSION={version}")
