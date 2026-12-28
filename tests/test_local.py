import io
import json
import random
import subprocess
import sys
import tarfile
from pathlib import Path

import joblib
import pytest
from botocore.exceptions import ReadTimeoutError
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]

import gate  # noqa: E402
import safety  # noqa: E402
import triage  # noqa: E402
from dataset import split_complaints  # noqa: E402

OUTPUT = {"summary": "VPN drops.", "handover_note": "Check VPN client logs.", "priority": "medium"}


def evaluate(tmp_path, shuffle):
    """Train, package and evaluate a model exactly as the pipeline's evaluation step does."""
    data = ROOT / "data/complaints.csv"
    texts, _, labels, _ = split_complaints(data)
    if shuffle:
        labels = random.Random(0).sample(labels, len(labels))
    model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(texts, labels)
    joblib.dump(model, tmp_path / "complaint_classifier.joblib")
    (tmp_path / "model-version.txt").write_text("test\n")
    with tarfile.open(tmp_path / "model.tar.gz", "w:gz") as archive:
        for name in ("complaint_classifier.joblib", "model-version.txt"):
            archive.add(tmp_path / name, arcname=name)
    subprocess.run([sys.executable, ROOT / "src/evaluate.py", "--model", tmp_path / "model.tar.gz",
                    "--data", data, "--report", tmp_path / "report.json"], check=True)
    return json.loads((tmp_path / "report.json").read_text())


def test_gate_accepts_good_model(tmp_path):
    assert gate.check(evaluate(tmp_path, shuffle=False)) == []


def test_gate_rejects_failing_model(tmp_path):
    failures = gate.check(evaluate(tmp_path, shuffle=True))
    print(failures)
    assert len(failures) == 2


def test_pii_masked():
    text = "Regards, Kamal Perera (kamal.perera@example.com, 071 2345678, EMP-1234) password is Abc@123"
    masked = safety.mask(text)
    for secret in ("Kamal", "@example", "2345678", "1234", "Abc@123"):
        assert secret not in masked


@pytest.mark.parametrize("raw", [
    "not json",
    json.dumps({**OUTPUT, "priority": "urgent"}),
    json.dumps({**OUTPUT, "handover_note": "Run rm -rf / on the laptop"}),
    json.dumps({**OUTPUT, "summary": "Contact a.b@example.com"}),
])
def test_bad_output_rejected(raw):
    with pytest.raises(safety.UnsafeOutput):
        safety.validate(raw)


class FakeSageMaker:
    def invoke_endpoint(self, **kwargs):
        return {"Body": io.BytesIO(b'{"category": "network", "score": 0.9}')}


class FakeBedrock:
    def __init__(self, fail=False):
        self.fail, self.prompt = fail, ""

    def apply_guardrail(self, **kwargs):
        return {"action": "NONE"}

    def converse(self, **kwargs):
        if self.fail:
            raise ReadTimeoutError(endpoint_url="https://bedrock")
        self.prompt = kwargs["messages"][0]["content"][0]["text"]
        return {"output": {"message": {"content": [{"text": json.dumps(OUTPUT)}]}}}


def test_success_sends_only_masked_text(monkeypatch):
    monkeypatch.setenv("GUARDRAIL_ID", "test")
    bedrock = FakeBedrock()
    result = triage.triage("VPN down, mail me at a.b@example.com", FakeSageMaker(), bedrock)
    assert result["team"] == "network" and not result["needs_manual_review"]
    assert "example.com" not in bedrock.prompt


def test_timeout_falls_back(monkeypatch):
    monkeypatch.setenv("GUARDRAIL_ID", "test")
    result = triage.triage("VPN down", FakeSageMaker(), FakeBedrock(fail=True))
    assert result["team"] == "network" and result["needs_manual_review"]
