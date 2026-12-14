"""Lee salidas públicas del stack y genera config.js sin credenciales."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stack", default="navidad-2026")
    cli.add_argument("--region", default="us-east-1")
    args = cli.parse_args()
    import boto3
    cfn = boto3.client("cloudformation", region_name=args.region)
    stack = cfn.describe_stacks(StackName=args.stack)["Stacks"][0]
    outputs = {item["OutputKey"]: item["OutputValue"] for item in stack["Outputs"]}
    config = dict(api=outputs["ApiUrl"].rstrip("/"), client=outputs["ClientId"], region=args.region)
    params = {p["ParameterKey"]: p["ParameterValue"] for p in stack.get("Parameters", [])}
    if params.get("AutoHeal") in {"true", "false"}:
        config.update(autoHeal=params["AutoHeal"] == "true",
                      checkedAt=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    target = Path(__file__).resolve().parents[1] / "frontend" / "config.js"
    target.write_text("const CONFIG = " + json.dumps(config) + ";\n", encoding="utf-8")
    print(json.dumps(outputs))


if __name__ == "__main__":
    main()
