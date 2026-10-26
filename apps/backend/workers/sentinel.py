"""MVP public-data sentinel worker.

The feed collection function intentionally returns simulated public artifacts.
Replace it with provider-specific collectors that obey each source's terms,
robots policies, rate limits, and applicable law before production use.
"""

from __future__ import annotations

import asyncio
import math
import re
from collections import Counter
from typing import Any

from ..models.scans import Finding

SECRET_PATTERNS: dict[str, re.Pattern[str]] = {
    "github_pat": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "generic_api_key": re.compile(r"(?i)(?:api[_-]?key|token|secret)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{20,})"),
}
HIGH_ENTROPY_TOKEN = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")


def shannon_entropy(value: str) -> float:
    """Calculate the Shannon entropy of a candidate token."""

    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def redact(value: str) -> str:
    if len(value) <= 8:
        return "[REDACTED]"
    return f"{value[:4]}…{value[-4:]}"


async def fetch_public_feed_data(target_domain: str | None, keywords: list[str]) -> list[dict[str, str]]:
    """Simulate normalized artifacts from approved public-source connectors."""

    await asyncio.sleep(0.05)
    target = target_domain or (keywords[0] if keywords else "target")
    return [
        {
            "source": "github_public_commit_stub",
            "content": f"Example public commit mentioning {target}. token=demo_not_a_real_secret_1234567890",
        },
        {
            "source": "public_paste_stub",
            "content": f"Public discussion for {target}; no credential is retained by this simulation.",
        },
    ]


def detect_exposures(artifacts: list[dict[str, str]]) -> list[Finding]:
    """Run basic regex and entropy checks, returning only redacted indicators."""

    findings: list[Finding] = []
    seen: set[tuple[str, str]] = set()
    for artifact in artifacts:
        content = artifact["content"]
        source = artifact["source"]
        for indicator_type, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(content):
                candidate = match.group(1) if match.lastindex else match.group(0)
                key = (source, candidate)
                if key not in seen:
                    seen.add(key)
                    findings.append(
                        Finding(
                            source=source,
                            indicator_type=indicator_type,
                            severity="high",
                            redacted_match=redact(candidate),
                            confidence=0.85,
                            context="Pattern match in a public-source artifact.",
                        )
                    )
        for match in HIGH_ENTROPY_TOKEN.finditer(content):
            candidate = match.group(0)
            if shannon_entropy(candidate) >= 3.7 and (source, candidate) not in seen:
                seen.add((source, candidate))
                findings.append(
                    Finding(
                        source=source,
                        indicator_type="high_entropy_token",
                        severity="medium",
                        redacted_match=redact(candidate),
                        confidence=0.55,
                        context="High-entropy token candidate detected in public content.",
                    )
                )
    return findings


async def run_sentinel_scan(target_domain: str | None, keywords: list[str]) -> dict[str, Any]:
    """Collect, detect, and prepare a minimal payload for a future AI evaluator."""

    artifacts = await fetch_public_feed_data(target_domain, keywords)
    findings = detect_exposures(artifacts)
    return {
        "target": {"domain": target_domain, "keywords": keywords},
        "findings": [finding.model_dump() for finding in findings],
        "ai_evaluation": {
            "status": "pending",
            "instruction": "Pass redacted findings to an approved AI risk-classification workflow.",
            "summary": f"Collected {len(artifacts)} public artifacts and identified {len(findings)} candidate exposures.",
        },
    }
