"""Registry for immutable, versioned evaluation datasets."""

from datasets import clinical_challenge_v1, clinical_risk_v1


REGISTRY = {
    clinical_risk_v1.VERSION: {
        "description": clinical_risk_v1.DESCRIPTION,
        "loader": clinical_risk_v1.build_cases,
        "hash": clinical_risk_v1.dataset_hash,
        "synthetic": True,
        "locales": ["de", "en"],
        "purpose": "regression",
    },
    clinical_challenge_v1.VERSION: {
        "description": clinical_challenge_v1.DESCRIPTION,
        "loader": clinical_challenge_v1.build_cases,
        "hash": clinical_challenge_v1.dataset_hash,
        "synthetic": True,
        "locales": ["de", "en"],
        "purpose": "limitation_probe",
    },
}


def list_datasets() -> list[dict]:
    result = []
    for version, config in REGISTRY.items():
        cases = config["loader"]()
        result.append({
            "version": version,
            "description": config["description"],
            "dataset_hash": config["hash"](cases),
            "case_count": len(cases),
            "synthetic": config["synthetic"],
            "locales": config["locales"],
            "purpose": config["purpose"],
        })
    return result


def load_dataset(version: str) -> tuple[list[dict], dict]:
    if version not in REGISTRY:
        raise KeyError(version)
    config = REGISTRY[version]
    cases = config["loader"]()
    return cases, {
        "version": version,
        "description": config["description"],
        "dataset_hash": config["hash"](cases),
        "case_count": len(cases),
        "synthetic": config["synthetic"],
        "locales": config["locales"],
        "purpose": config["purpose"],
    }
