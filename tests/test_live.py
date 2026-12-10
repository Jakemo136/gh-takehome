import os
from pathlib import Path

import pytest
from dotenv import dotenv_values, find_dotenv

SAMPLE_PDF = Path(__file__).parents[1] / "DME Patient Demo Document CPAP.fax.pdf"

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE") != "1",
    reason="sends the sample to real Claude for about $0.04; set RUN_LIVE=1",
)


def test_real_claude_transcribes_the_sample_exactly_as_printed(client, login, upload, monkeypatch):
    env = dotenv_values(find_dotenv(usecwd=True))
    for name in ("ANTHROPIC_API_KEY", "EXTRACTION_EFFORT"):
        if env.get(name):
            monkeypatch.setenv(name, env[name])
    headers = login()

    response = upload(headers, pdf=SAMPLE_PDF.read_bytes(), filename=SAMPLE_PDF.name)

    assert response.status_code == 201
    order = response.json()
    fields = order["fields"]
    assert fields["patient_dob"]["value"] == "12/05/1900"
    assert fields["ordering_provider_name"]["value"] == "Arjun Raj D.P.M"
    assert [o["text"] for o in fields["ordering_provider_npi"]["occurrences"]] == ["9182734556"]
    every_text = [o["text"] for field in fields.values() for o in field["occurrences"]]
    assert not [text for text in every_text if "House" in text]
    assert client.get(f"/orders/{order['id']}", headers=headers).json() == order
