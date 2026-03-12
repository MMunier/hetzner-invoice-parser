import csv
import io
import logging
import re
from pathlib import Path
from typing import Any

import pypdf
import requests

logger = logging.getLogger(__name__)


def fetch_usage_csv(pdf_path: Path) -> str:
    reader = pypdf.PdfReader(pdf_path)

    usage_url = None
    for page in reader.pages:
        for annot in page.annotations or []:
            obj = annot.get_object()
            if obj.get("/Subtype") == "/Link":
                uri = obj.get("/A", {}).get("/URI", "")
                if "usage.hetzner.com" in uri:
                    usage_url = uri
                    break
        if usage_url:
            break
    if not usage_url:
        raise ValueError("Could not find usage.hetzner.com URL in PDF")
    logger.info("Found usage URL: %s", usage_url)

    text = "".join(page.extract_text() for page in reader.pages)
    customer_id_match = re.search(r"Customer ID:\s*(K\d+)", text)
    if not customer_id_match:
        raise ValueError("Could not find Customer ID in PDF")
    customer_id = customer_id_match.group(1)
    logger.info("Found customer ID: %s", customer_id)

    logger.info("Requesting CSV for invoice")
    response = requests.get(
        usage_url,
        params={"csv": "", "cn": customer_id},
        headers={
            "Alt-Used": "usage.hetzner.com",
            "Priority": "u=0, i",
            "Referrer": usage_url,
        },
    )
    return response.content.decode("utf-8")


def load_usage_csv(csv_path: Path) -> list[dict[str, Any]]:
    text = csv_path.read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)
